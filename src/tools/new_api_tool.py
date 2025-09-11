"""
New API Tool that uses the shared TestAPIConnector.
"""
from typing import Dict, Any, Optional
from langchain_core.tools import tool
from langchain_core.runnables import RunnableConfig


@tool
async def new_api_tool(endpoint: str, data: Optional[str] = None, config: RunnableConfig = None) -> str:
    """
    Make an API call using the shared TestAPIConnector.
    
    Args:
        endpoint: The API endpoint to call
        data: Optional JSON string data to send with the request
        config: LangChain runnable config containing the API connector
        
    Returns:
        String representation of the API response
    """
    # Get the API connector from the configuration
    api_connector = None
    if config and "configurable" in config:
        api_connector = config["configurable"].get("api_connector")
    
    if not api_connector:
        return "Error: No API connector available. Make sure the agent session is properly configured."
    
    if not api_connector.is_connected:
        return "Error: API connector is not connected."
    
    try:
        # Parse data if provided
        request_data = None
        if data:
            import json
            try:
                request_data = json.loads(data)
            except json.JSONDecodeError:
                return f"Error: Invalid JSON data provided: {data}"
        
        # Make the API call
        response = await api_connector.make_api_call(endpoint, request_data)
        
        # Format response for the agent
        return f"API call to '{endpoint}' successful. Response: {response['response']}"
        
    except Exception as e:
        return f"Error making API call to '{endpoint}': {str(e)}"


# Synchronous version for compatibility
@tool 
def new_api_tool_sync(endpoint: str, data: Optional[str] = None, config: RunnableConfig = None) -> str:
    """
    Make a synchronous API call using the shared TestAPIConnector.
    
    Args:
        endpoint: The API endpoint to call
        data: Optional JSON string data to send with the request
        config: LangChain runnable config containing the API connector
        
    Returns:
        String representation of the API response
    """
    # Get the API connector from the configuration
    api_connector = None
    if config and "configurable" in config:
        api_connector = config["configurable"].get("api_connector")
    
    if not api_connector:
        return "Error: No API connector available. Make sure the agent session is properly configured."
    
    if not api_connector.is_connected:
        return "Error: API connector is not connected."
    
    try:
        # Parse data if provided
        request_data = None
        if data:
            import json
            try:
                request_data = json.loads(data)
            except json.JSONDecodeError:
                return f"Error: Invalid JSON data provided: {data}"
        
        # Make the API call
        response = api_connector.make_api_call_sync(endpoint, request_data)
        
        # Format response for the agent
        return f"API call to '{endpoint}' successful. Response: {response['response']}"
        
    except Exception as e:
        return f"Error making API call to '{endpoint}': {str(e)}"