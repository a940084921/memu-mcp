"""Tests for memory tools with updated client wrapper"""

import pytest
from unittest.mock import AsyncMock, MagicMock

from memu_mcp_server.tools import MemoryTools
from memu_mcp_server.memu_client import MemuClientWrapper
from memu_mcp_server.logger import MemuLogger


class TestMemoryToolsWithRealClient:
    """Test memory tools with real client wrapper implementation"""
    
    @pytest.fixture
    def mock_config(self):
        """Create a mock config"""
        config = MagicMock()
        config.memu_base_url = "https://api.memu.example.com"
        config.memu_api_key = "test_api_key"
        return config
    
    @pytest.fixture
    def mock_logger(self):
        """Create a mock logger"""
        logger = MagicMock(spec=MemuLogger)
        return logger
    
    @pytest.fixture
    def real_client_wrapper(self, mock_config, mock_logger):
        """Create a real client wrapper instance (not mocked)"""
        client = MemuClientWrapper(mock_config)
        client.set_logger(mock_logger)
        # Mock the client to avoid real API calls
        client._client = MagicMock()
        client._client.memorize_conversation = MagicMock()
        return client
    
    @pytest.fixture
    def memory_tools(self, real_client_wrapper, mock_logger):
        """Create memory tools instance with real client wrapper"""
        return MemoryTools(real_client_wrapper, mock_logger)
    
    @pytest.mark.asyncio
    async def test_manage_memory_update_not_implemented(self, memory_tools):
        """Test manage_memory update action with NotImplementedError"""
        arguments = {
            "action": "update",
            "memory_id": "mem_001",
            "new_content": "Updated content",
            "user_id": "test_user"
        }
        
        with pytest.raises(NotImplementedError) as exc_info:
            await memory_tools.manage_memory(arguments)
        
        assert "Memory update is not yet supported" in str(exc_info.value)
        assert "Follow-up work needed" in str(exc_info.value)
        assert "memu-py SDK" in str(exc_info.value)
    
    @pytest.mark.asyncio
    async def test_get_memory_stats_not_implemented(self, memory_tools):
        """Test get_memory_stats with NotImplementedError"""
        arguments = {
            "user_id": "test_user",
            "include_details": True
        }
        
        with pytest.raises(NotImplementedError) as exc_info:
            await memory_tools.get_memory_stats(arguments)
        
        assert "Memory statistics retrieval is not yet supported" in str(exc_info.value)
        assert "Follow-up work needed" in str(exc_info.value)
        assert "memu-py SDK" in str(exc_info.value)
    
    @pytest.mark.asyncio
    async def test_delete_memory_with_limitation_note(self, memory_tools, real_client_wrapper):
        """Test delete_memory includes limitation note"""
        # Mock successful delete response
        mock_response = MagicMock()
        mock_response.success = True
        mock_response.deleted_count = 5
        
        real_client_wrapper._client.delete_memories = MagicMock(return_value=mock_response)
        
        arguments = {
            "action": "delete",
            "memory_id": "mem_001",
            "user_id": "test_user"
        }
        
        result = await memory_tools.manage_memory(arguments)
        
        assert result["success"] is True
        assert "note" in result
        assert "all memories for user" in result["note"].lower()
        assert result["memory_id"] == "mem_001"
        assert result["deleted_count"] == 5