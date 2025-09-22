"""
Tool for querying the session-specific temporary database.
This allows the agent to analyze data that was downloaded during the chat session.
"""
from typing import Dict, List, Union, Any, Annotated
from langchain_core.tools import tool
from langgraph.prebuilt import InjectedState
from src.database import TemporaryDatabaseHandler
import logging

logger = logging.getLogger(__name__)


@tool
def query_session_database(query: str, state: Annotated[dict, InjectedState]) -> Union[List[Dict], str]:
    """
    Execute a SQL query on the session-specific database.
    
    This tool allows you to query data that was downloaded and stored
    in this chat session. Each session has its own isolated database.
    
    Args:
        query: SQL query to execute (e.g., "SELECT * FROM table_name LIMIT 10")
        
    Returns:
        Query results as a list of dictionaries, or an error message if the query fails
        
    Examples:
        - "SELECT * FROM sales_data LIMIT 5"
        - "SELECT COUNT(*) as total FROM customers"
        - "SELECT product, SUM(revenue) as total_revenue FROM sales GROUP BY product"
    """
    try:
        # Get thread_id from the injected state
        thread_id = state.get("thread_id", "default")
        
        # Get or create the database handler for this session
        db_handler = TemporaryDatabaseHandler.get_or_create(thread_id)
        
        # Execute the query
        results = db_handler.query_data(query)
        
        # If it's an error message (string), return it
        if isinstance(results, str):
            return results
        
        # Format results for display and include toolDisplayQuery for frontend tables
        response = {
            "results": results,
            "toolDisplayQuery": query,
            "row_count": len(results)
        }
        
        if len(results) == 0:
            response["message"] = "Query executed successfully but returned no results."
        elif len(results) > 20:
            response["message"] = f"Results truncated. Showing first 20 of {len(results)} rows."
            response["results"] = results[:20]
            
        return response
            
    except Exception as e:
        error_msg = f"Database query error: {str(e)}"
        logger.error(error_msg)
        return error_msg

# Helper function for the agent to use when downloading data
def store_downloaded_data(json_data: Union[List[Dict], Dict], table_name: str, thread_id: str) -> bool:
    """
    Helper function to store downloaded data in the session database.
    This is called by other tools (like download_dataset) to save data.
    
    Args:
        json_data: The data to store (list of dicts or single dict)
        table_name: Name of the table to create
        thread_id: The thread ID for the current session
        
    Returns:
        True if successful, False otherwise
    """
    # try:
    db_handler = TemporaryDatabaseHandler.get_or_create(thread_id)
    print(f"DB Handler initialized")
    return db_handler.write_data(json_data, table_name)
    # except Exception as e:
    #     logger.error(f"Error storing downloaded data: {e}")
    #     return False