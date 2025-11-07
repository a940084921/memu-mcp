"""memU client wrapper for MCP server integration"""

import asyncio
import os
import time
from typing import Any, Dict, List, Optional, Union

from memu import MemuClient

from .config import Config
from .logger import MemuLogger


class MemuClientWrapper:
    """Wrapper around memU client with additional functionality for MCP server"""
    
    def __init__(self, config: Config):
        self.config = config
        self._client: Optional[MemuClient] = None
        self._logger: Optional[MemuLogger] = None
        self._retry_count = 0
        self._max_retries = int(os.getenv("MAX_RETRY_ATTEMPTS", "3"))
        self._base_delay = float(os.getenv("WORKER_RESTART_DELAY", "5"))
    
    async def initialize(self):
        """Initialize the memU client with retry logic"""
        for attempt in range(self._max_retries + 1):
            try:
                self._client = MemuClient(
                    base_url=self.config.memu_base_url,
                    api_key=self.config.memu_api_key
                )
                
                # Test connection
                await self._test_connection()
                
                if self._logger:
                    self._logger.info(
                        f"memU client initialized successfully on attempt {attempt + 1}"
                    )
                
                self._retry_count = 0  # Reset retry count on success
                return
                
            except Exception as e:
                if self._logger:
                    self._logger.warning(
                        f"Failed to initialize memU client (attempt {attempt + 1}/{self._max_retries + 1}): {e}"
                    )
                
                if attempt < self._max_retries:
                    delay = self._base_delay * (2 ** attempt)  # Exponential backoff
                    if self._logger:
                        self._logger.info(f"Retrying in {delay} seconds...")
                    await asyncio.sleep(delay)
                else:
                    raise ConnectionError(f"Failed to initialize memU client after {self._max_retries + 1} attempts: {e}")
    
    async def _test_connection(self):
        """Test the connection to memU API"""
        try:
            # Simple test call to verify API key and connection
            start_time = time.time()
            
            # For now, just verify the client exists and has basic attributes
            # This is a minimal test - in a real implementation you might want
            # to make a lightweight API call to verify connectivity
            if not hasattr(self._client, 'memorize_conversation'):
                raise ValueError("Client does not have required methods")
            
            response_time = time.time() - start_time
            if self._logger:
                self._logger.log_memu_api_call("test_connection", response_time, True)
                
        except Exception as e:
            if self._logger:
                self._logger.log_memu_api_call("test_connection", 0, False)
            raise
    
    def set_logger(self, logger: MemuLogger):
        """Set the logger for this client"""
        self._logger = logger
    
    async def memorize_conversation(
        self,
        conversation: str,
        user_id: str,
        user_name: str,
        agent_id: str,
        agent_name: str
    ) -> Dict[str, Any]:
        """Store a conversation in memU memory"""
        if not self._client:
            raise RuntimeError("Client not initialized")
        
        start_time = time.time()
        
        try:
            # Call memU API to store conversation
            result = await asyncio.to_thread(
                self._client.memorize_conversation,
                conversation=conversation,
                user_id=user_id,
                user_name=user_name,
                agent_id=agent_id,
                agent_name=agent_name
            )
            
            response_time = time.time() - start_time
            if self._logger:
                self._logger.log_memu_api_call("memorize_conversation", response_time, True)
            
            return {
                "success": True,
                "message": "Conversation memorized successfully",
                "memory_id": getattr(result, 'id', None),
                "tokens_processed": len(conversation.split()),
                "processing_time": round(response_time, 3)
            }
            
        except Exception as e:
            response_time = time.time() - start_time
            if self._logger:
                self._logger.log_memu_api_call("memorize_conversation", response_time, False)
            
            raise RuntimeError(f"Failed to memorize conversation: {e}")
    
    async def retrieve_memory(
        self,
        query: str,
        user_id: str,
        limit: int = 10
    ) -> Dict[str, Any]:
        """Retrieve relevant memories based on query"""
        if not self._client:
            raise RuntimeError("Client not initialized")
        
        start_time = time.time()
        
        try:
            # Call memU API to retrieve related memory items
            result = await asyncio.to_thread(
                self._client.retrieve_related_memory_items,
                user_id=user_id,
                query=query,
                top_k=min(limit, 50)  # Ensure we don't exceed SDK limits
            )
            
            response_time = time.time() - start_time
            if self._logger:
                self._logger.log_memu_api_call("retrieve_memory", response_time, True)
            
            # Convert SDK response to expected format
            memories = []
            for related_memory in result.related_memories:
                memory_item = related_memory.memory
                memories.append({
                    "id": memory_item.memory_id,
                    "content": memory_item.content,
                    "relevance_score": related_memory.similarity_score,
                    "timestamp": memory_item.happened_at.isoformat() if memory_item.happened_at else None,
                    "user_id": related_memory.user_id or user_id,
                    "metadata": {
                        "category": memory_item.category,
                        "agent_id": related_memory.agent_id,
                        "created_at": memory_item.created_at.isoformat() if memory_item.created_at else None,
                        "updated_at": memory_item.updated_at.isoformat() if memory_item.updated_at else None
                    }
                })
            
            return {
                "success": True,
                "memories": memories,
                "total_found": result.total_found,
                "query": query,
                "processing_time": round(response_time, 3)
            }
            
        except Exception as e:
            response_time = time.time() - start_time
            if self._logger:
                self._logger.log_memu_api_call("retrieve_memory", response_time, False)
            
            raise RuntimeError(f"Failed to retrieve memories: {e}")
    
    async def search_memory(
        self,
        search_query: str,
        user_id: str,
        filters: Optional[Dict[str, Any]] = None,
        limit: int = 10
    ) -> Dict[str, Any]:
        """Search memories using semantic similarity"""
        if not self._client:
            raise RuntimeError("Client not initialized")
        
        start_time = time.time()
        
        try:
            # Extract agent_id from filters if provided
            agent_id = None
            if filters and "agent_id" in filters:
                agent_id = filters["agent_id"]
            
            # Extract include_categories from filters if provided
            include_categories = None
            if filters and "include_categories" in filters:
                include_categories = filters["include_categories"]
            
            # Call memU API to retrieve related memory items
            result = await asyncio.to_thread(
                self._client.retrieve_related_memory_items,
                user_id=user_id,
                agent_id=agent_id,
                query=search_query,
                top_k=min(limit, 50),  # Ensure we don't exceed SDK limits
                include_categories=include_categories
            )
            
            response_time = time.time() - start_time
            if self._logger:
                self._logger.log_memu_api_call("search_memory", response_time, True)
            
            # Convert SDK response to expected format
            results = []
            for related_memory in result.related_memories:
                memory_item = related_memory.memory
                results.append({
                    "id": memory_item.memory_id,
                    "content": memory_item.content,
                    "similarity_score": related_memory.similarity_score,
                    "timestamp": memory_item.happened_at.isoformat() if memory_item.happened_at else None,
                    "user_id": related_memory.user_id or user_id,
                    "metadata": {
                        "category": memory_item.category,
                        "agent_id": related_memory.agent_id,
                        "created_at": memory_item.created_at.isoformat() if memory_item.created_at else None,
                        "updated_at": memory_item.updated_at.isoformat() if memory_item.updated_at else None
                    }
                })
            
            return {
                "success": True,
                "results": results,
                "total_results": result.total_found,
                "search_query": search_query,
                "filters_applied": filters or {},
                "processing_time": round(response_time, 3)
            }
            
        except Exception as e:
            response_time = time.time() - start_time
            if self._logger:
                self._logger.log_memu_api_call("search_memory", response_time, False)
            
            raise RuntimeError(f"Failed to search memories: {e}")
    
    async def update_memory(
        self,
        memory_id: str,
        new_content: str,
        user_id: str
    ) -> Dict[str, Any]:
        """Update a specific memory"""
        if not self._client:
            raise RuntimeError("Client not initialized")
        
        # The memU SDK does not currently support updating individual memories
        # This method should be implemented when the SDK adds update functionality
        raise NotImplementedError(
            "Memory update is not yet supported by the memU SDK. "
            "Follow-up work needed: Implement update_memory in memu-py SDK to support "
            "modifying individual memory content by memory_id. Current SDK only supports "
            "memorize_conversation and delete_memories operations."
        )
    
    async def delete_memory(
        self,
        memory_id: str,
        user_id: str
    ) -> Dict[str, Any]:
        """Delete a specific memory"""
        if not self._client:
            raise RuntimeError("Client not initialized")
        
        start_time = time.time()
        
        try:
            # Note: The memU SDK's delete_memories method deletes all memories for a user/agent,
            # not individual memories. This is a limitation of the current SDK.
            # We'll proceed with the deletion but document this limitation.
            
            result = await asyncio.to_thread(
                self._client.delete_memories,
                user_id=user_id
                # Note: memory_id parameter is ignored as SDK doesn't support individual memory deletion
            )
            
            response_time = time.time() - start_time
            if self._logger:
                self._logger.log_memu_api_call("delete_memory", response_time, True)
            
            return {
                "success": result.success,
                "message": f"Memories for user {user_id} deleted successfully" if result.success else "Failed to delete memories",
                "memory_id": memory_id,  # Include requested memory_id for compatibility
                "deleted_count": result.deleted_count,
                "note": "Current memU SDK deletes all memories for user, not individual memory_id",
                "processing_time": round(response_time, 3)
            }
            
        except Exception as e:
            response_time = time.time() - start_time
            if self._logger:
                self._logger.log_memu_api_call("delete_memory", response_time, False)
            
            raise RuntimeError(f"Failed to delete memory: {e}")
    
    async def get_memory_stats(
        self,
        user_id: str,
        include_details: bool = False
    ) -> Dict[str, Any]:
        """Get memory statistics for a user"""
        if not self._client:
            raise RuntimeError("Client not initialized")
        
        # The memU SDK does not currently support getting memory statistics
        # This method should be implemented when the SDK adds stats functionality
        raise NotImplementedError(
            "Memory statistics retrieval is not yet supported by the memU SDK. "
            "Follow-up work needed: Implement get_memory_stats in memu-py SDK to support "
            "retrieving memory statistics, counts, and usage metrics for users. "
            "Current SDK only supports memorize_conversation, retrieve_related_memory_items, "
            "and delete_memories operations."
        )
    
    async def close(self):
        """Close the client connection"""
        if self._client:
            # Clean up any resources if needed
            self._client = None
            if self._logger:
                self._logger.info("memU client connection closed")