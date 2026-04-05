"""Tests for memU client wrapper implementation"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime

from memu_mcp_server.memu_client import MemuClientWrapper
from memu_mcp_server.config import Config
from memu_mcp_server.logger import MemuLogger


class TestMemuClientWrapper:
    """Test memU client wrapper functionality"""
    
    @pytest.fixture
    def mock_config(self):
        """Create a mock config"""
        config = MagicMock(spec=Config)
        config.memu_base_url = "https://api.memu.example.com"
        config.memu_api_key = "test_api_key"
        return config
    
    @pytest.fixture
    def mock_logger(self):
        """Create a mock logger"""
        logger = MagicMock(spec=MemuLogger)
        return logger
    
    @pytest.fixture
    def client_wrapper(self, mock_config, mock_logger):
        """Create client wrapper instance"""
        client = MemuClientWrapper(mock_config)
        client.set_logger(mock_logger)
        return client
    
    @pytest.fixture
    def initialized_client(self, client_wrapper):
        """Create an initialized client wrapper"""
        client_wrapper._client = MagicMock()
        return client_wrapper
    
    # Test retrieve_memory implementation
    @pytest.mark.asyncio
    async def test_retrieve_memory_success(self, initialized_client):
        """Test successful memory retrieval using real SDK method"""
        # Mock SDK response
        mock_memory_item = MagicMock()
        mock_memory_item.memory_id = "mem_001"
        mock_memory_item.content = "Test memory content"
        mock_memory_item.happened_at = datetime(2024, 1, 1, 12, 0, 0)
        mock_memory_item.created_at = datetime(2024, 1, 1, 12, 0, 0)
        mock_memory_item.updated_at = datetime(2024, 1, 1, 12, 0, 0)
        mock_memory_item.category = "conversation"
        
        mock_related_memory = MagicMock()
        mock_related_memory.memory = mock_memory_item
        mock_related_memory.similarity_score = 0.85
        mock_related_memory.user_id = "test_user"
        mock_related_memory.agent_id = "test_agent"
        
        mock_sdk_response = MagicMock()
        mock_sdk_response.related_memories = [mock_related_memory]
        mock_sdk_response.total_found = 1
        
        with patch('asyncio.to_thread', return_value=mock_sdk_response):
            result = await initialized_client.retrieve_memory(
                query="test query",
                user_id="test_user",
                limit=10
            )
        
        assert result["success"] is True
        assert len(result["memories"]) == 1
        memory = result["memories"][0]
        assert memory["id"] == "mem_001"
        assert memory["content"] == "Test memory content"
        assert memory["relevance_score"] == 0.85
        assert memory["user_id"] == "test_user"
        assert memory["metadata"]["category"] == "conversation"
        assert memory["metadata"]["agent_id"] == "test_agent"
        assert result["total_found"] == 1
        assert result["query"] == "test query"
        assert "processing_time" in result
    
    @pytest.mark.asyncio
    async def test_retrieve_memory_with_limit(self, initialized_client):
        """Test retrieve_memory respects limit parameter"""
        mock_sdk_response = MagicMock()
        mock_sdk_response.related_memories = []
        mock_sdk_response.total_found = 0
        
        with patch('asyncio.to_thread', return_value=mock_sdk_response) as mock_to_thread:
            await initialized_client.retrieve_memory(
                query="test",
                user_id="test_user",
                limit=60  # Above SDK limit
            )
            
            # Should cap at 50
            mock_to_thread.assert_called_once()
            call_args = mock_to_thread.call_args[1]
            assert call_args["top_k"] == 50
    
    @pytest.mark.asyncio
    async def test_retrieve_memory_sdk_error(self, initialized_client):
        """Test retrieve_memory handles SDK errors"""
        with patch('asyncio.to_thread', side_effect=Exception("SDK error")):
            with pytest.raises(RuntimeError, match="Failed to retrieve memories"):
                await initialized_client.retrieve_memory(
                    query="test",
                    user_id="test_user"
                )
    
    # Test search_memory implementation
    @pytest.mark.asyncio
    async def test_search_memory_success(self, initialized_client):
        """Test successful memory search using real SDK method"""
        # Mock SDK response
        mock_memory_item = MagicMock()
        mock_memory_item.memory_id = "mem_002"
        mock_memory_item.content = "Search result content"
        mock_memory_item.happened_at = datetime(2024, 1, 1, 12, 0, 0)
        mock_memory_item.created_at = datetime(2024, 1, 1, 12, 0, 0)
        mock_memory_item.updated_at = datetime(2024, 1, 1, 12, 0, 0)
        mock_memory_item.category = "fact"
        
        mock_related_memory = MagicMock()
        mock_related_memory.memory = mock_memory_item
        mock_related_memory.similarity_score = 0.92
        mock_related_memory.user_id = "test_user"
        mock_related_memory.agent_id = "search_agent"
        
        mock_sdk_response = MagicMock()
        mock_sdk_response.related_memories = [mock_related_memory]
        mock_sdk_response.total_found = 1
        
        filters = {"agent_id": "search_agent", "include_categories": ["fact"]}
        
        with patch('asyncio.to_thread', return_value=mock_sdk_response) as mock_to_thread:
            result = await initialized_client.search_memory(
                search_query="search test",
                user_id="test_user",
                filters=filters,
                limit=5
            )
            
            # Verify correct parameters passed to SDK
            mock_to_thread.assert_called_once()
            call_args = mock_to_thread.call_args[1]
            assert call_args["user_id"] == "test_user"
            assert call_args["agent_id"] == "search_agent"
            assert call_args["query"] == "search test"
            assert call_args["top_k"] == 5
            assert call_args["include_categories"] == ["fact"]
        
        assert result["success"] is True
        assert len(result["results"]) == 1
        search_result = result["results"][0]
        assert search_result["id"] == "mem_002"
        assert search_result["content"] == "Search result content"
        assert search_result["similarity_score"] == 0.92
        assert result["total_results"] == 1
        assert result["search_query"] == "search test"
        assert result["filters_applied"] == filters
        assert "processing_time" in result
    
    @pytest.mark.asyncio
    async def test_search_memory_no_filters(self, initialized_client):
        """Test search_memory with no filters"""
        mock_sdk_response = MagicMock()
        mock_sdk_response.related_memories = []
        mock_sdk_response.total_found = 0
        
        with patch('asyncio.to_thread', return_value=mock_sdk_response) as mock_to_thread:
            await initialized_client.search_memory(
                search_query="test",
                user_id="test_user"
            )
            
            call_args = mock_to_thread.call_args[1]
            assert call_args["agent_id"] is None
            assert call_args["include_categories"] is None
    
    # Test delete_memory implementation
    @pytest.mark.asyncio
    async def test_delete_memory_success(self, initialized_client):
        """Test successful memory deletion using real SDK method"""
        mock_sdk_response = MagicMock()
        mock_sdk_response.success = True
        mock_sdk_response.deleted_count = 5
        
        with patch('asyncio.to_thread', return_value=mock_sdk_response) as mock_to_thread:
            result = await initialized_client.delete_memory(
                memory_id="mem_001",
                user_id="test_user"
            )
            
            # Verify SDK call
            mock_to_thread.assert_called_once()
            call_args = mock_to_thread.call_args[1]
            assert call_args["user_id"] == "test_user"
        
        assert result["success"] is True
        assert "deleted successfully" in result["message"]
        assert result["memory_id"] == "mem_001"  # Included for compatibility
        assert result["deleted_count"] == 5
        assert "note" in result  # Should include limitation note
        assert "processing_time" in result
    
    @pytest.mark.asyncio
    async def test_delete_memory_sdk_error(self, initialized_client):
        """Test delete_memory handles SDK errors"""
        with patch('asyncio.to_thread', side_effect=Exception("SDK error")):
            with pytest.raises(RuntimeError, match="Failed to delete memory"):
                await initialized_client.delete_memory(
                    memory_id="mem_001",
                    user_id="test_user"
                )
    
    # Test NotImplementedError methods
    @pytest.mark.asyncio
    async def test_update_memory_not_implemented(self, initialized_client):
        """Test update_memory raises NotImplementedError"""
        with pytest.raises(NotImplementedError) as exc_info:
            await initialized_client.update_memory(
                memory_id="mem_001",
                new_content="Updated content",
                user_id="test_user"
            )
        
        assert "Memory update is not yet supported" in str(exc_info.value)
        assert "Follow-up work needed" in str(exc_info.value)
        assert "memu-py SDK" in str(exc_info.value)
    
    @pytest.mark.asyncio
    async def test_get_memory_stats_not_implemented(self, initialized_client):
        """Test get_memory_stats raises NotImplementedError"""
        with pytest.raises(NotImplementedError) as exc_info:
            await initialized_client.get_memory_stats(
                user_id="test_user",
                include_details=True
            )
        
        assert "Memory statistics retrieval is not yet supported" in str(exc_info.value)
        assert "Follow-up work needed" in str(exc_info.value)
        assert "memu-py SDK" in str(exc_info.value)
    
    # Test client initialization
    @pytest.mark.asyncio
    async def test_initialize_success(self, client_wrapper, mock_config):
        """Test successful client initialization"""
        with patch('memu_mcp_server.memu_client.MemuClient') as mock_memu_client:
            mock_client_instance = MagicMock()
            mock_client_instance.memorize_conversation = MagicMock()  # Add required method
            mock_memu_client.return_value = mock_client_instance
            
            await client_wrapper.initialize()
            
            assert client_wrapper._client == mock_client_instance
            mock_memu_client.assert_called_once_with(
                base_url=mock_config.memu_base_url,
                api_key=mock_config.memu_api_key
            )
    
    @pytest.mark.asyncio
    async def test_initialize_with_retry(self, client_wrapper, mock_config):
        """Test client initialization with retry logic"""
        with patch('memu_mcp_server.memu_client.MemuClient') as mock_memu_client, \
             patch('asyncio.sleep') as mock_sleep:
            
            # Create mock instances - first one fails connection test, second succeeds
            mock_client_fail = MagicMock()
            mock_client_fail.memorize_conversation = MagicMock()
            
            mock_client_success = MagicMock()
            mock_client_success.memorize_conversation = MagicMock()
            
            # First attempt fails during _test_connection, second succeeds
            mock_memu_client.side_effect = [mock_client_fail, mock_client_success]
            
            # Mock the _test_connection to fail on first attempt
            original_test_connection = client_wrapper._test_connection
            call_count = 0
            async def mock_test_connection():
                nonlocal call_count
                call_count += 1
                if call_count == 1:
                    raise Exception("Connection failed")
                # Second attempt succeeds
            
            client_wrapper._test_connection = mock_test_connection
            
            await client_wrapper.initialize()
            
            # Restore original method
            client_wrapper._test_connection = original_test_connection
            
            assert mock_memu_client.call_count == 2
            assert mock_sleep.call_count == 1
            assert client_wrapper._client == mock_client_success
    
    @pytest.mark.asyncio
    async def test_initialize_max_retries_exceeded(self, client_wrapper, mock_config):
        """Test client initialization when max retries exceeded"""
        with patch('memu_mcp_server.memu_client.MemuClient') as mock_memu_client, \
             patch('asyncio.sleep') as mock_sleep:
            
            # Create mock client instances
            mock_client_instance = MagicMock()
            mock_client_instance.memorize_conversation = MagicMock()
            mock_memu_client.return_value = mock_client_instance
            
            # Mock _test_connection to always fail
            async def mock_test_connection():
                raise Exception("Connection failed")
            
            client_wrapper._test_connection = mock_test_connection
            
            with pytest.raises(ConnectionError, match="Failed to initialize memU client after"):
                await client_wrapper.initialize()
            
            # Should be called max_retries + 1 times
            assert mock_memu_client.call_count == 4  # 3 retries + 1 initial
            assert mock_sleep.call_count == 3
    
    # Test error handling
    @pytest.mark.asyncio
    async def test_methods_not_initialized(self, client_wrapper):
        """Test methods raise error when client not initialized"""
        with pytest.raises(RuntimeError, match="Client not initialized"):
            await client_wrapper.retrieve_memory("test", "user")
        
        with pytest.raises(RuntimeError, match="Client not initialized"):
            await client_wrapper.search_memory("test", "user")
        
        with pytest.raises(RuntimeError, match="Client not initialized"):
            await client_wrapper.delete_memory("mem_001", "user")
        
        with pytest.raises(RuntimeError, match="Client not initialized"):
            await client_wrapper.update_memory("mem_001", "content", "user")
        
        with pytest.raises(RuntimeError, match="Client not initialized"):
            await client_wrapper.get_memory_stats("user")
    
    def test_set_logger(self, client_wrapper, mock_logger):
        """Test setting logger"""
        client_wrapper.set_logger(mock_logger)
        assert client_wrapper._logger == mock_logger
    
    @pytest.mark.asyncio
    async def test_close(self, initialized_client):
        """Test closing client connection"""
        await initialized_client.close()
        assert initialized_client._client is None