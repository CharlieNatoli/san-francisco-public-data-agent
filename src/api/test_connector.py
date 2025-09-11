"""
Test API Connector for demonstration purposes.
"""
import asyncio
from typing import Any, Dict, Optional


class TestAPIConnector:
    """
    A test API connector that manages connection lifecycle.
    """
    
    def __init__(self):
        self.is_connected = False
        self._session = None
        
    async def connect(self) -> None:
        """
        Establish connection to the API.
        """
        if self.is_connected:
            return
            
        # Simulate connection setup
        await asyncio.sleep(0.1)
        self.is_connected = True
        self._session = {"connected_at": asyncio.get_event_loop().time()}
        print("TestAPIConnector: Connected")
        
    def connect_sync(self) -> None:
        """
        Synchronous version of connect for non-async usage.
        """
        if self.is_connected:
            return
            
        # Simulate connection setup
        self.is_connected = True
        self._session = {"connected_at": "sync_connection"}
        print("TestAPIConnector: Connected (sync)")
        
    async def make_api_call(self, endpoint: str, data: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Make an API call through this connector.
        
        Args:
            endpoint: The API endpoint to call
            data: Optional data to send with the request
            
        Returns:
            API response as dictionary
            
        Raises:
            RuntimeError: If not connected
        """
        if not self.is_connected:
            raise RuntimeError("API connector is not connected. Call connect() first.")
            
        # Simulate API call
        await asyncio.sleep(0.05)
        
        return {
            "endpoint": endpoint,
            "data": data,
            "status": "success",
            "response": f"Mock response from {endpoint}",
            "session_info": self._session
        }
        
    def make_api_call_sync(self, endpoint: str, data: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Synchronous version of make_api_call.
        
        Args:
            endpoint: The API endpoint to call
            data: Optional data to send with the request
            
        Returns:
            API response as dictionary
            
        Raises:
            RuntimeError: If not connected
        """
        if not self.is_connected:
            raise RuntimeError("API connector is not connected. Call connect() first.")
            
        return {
            "endpoint": endpoint,
            "data": data,
            "status": "success",
            "response": f"Mock response from {endpoint}",
            "session_info": self._session
        }
        
    async def close(self) -> None:
        """
        Close the connection and clean up resources.
        """
        if not self.is_connected:
            return
            
        # Simulate cleanup
        await asyncio.sleep(0.05)
        self.is_connected = False
        self._session = None
        print("TestAPIConnector: Disconnected")
        
    def close_sync(self) -> None:
        """
        Synchronous version of close.
        """
        if not self.is_connected:
            return
            
        self.is_connected = False
        self._session = None
        print("TestAPIConnector: Disconnected (sync)")
        
    def __enter__(self):
        """Context manager entry."""
        self.connect_sync()
        return self
        
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.close_sync()