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
        
        # Format results for display
        if len(results) == 0:
            return "Query executed successfully but returned no results."
        elif len(results) > 100:
            # Truncate very large results
            return results[:100] + [{"note": f"Results truncated. Showing first 100 of {len(results)} rows."}]
        else:
            return results
            
    except Exception as e:
        error_msg = f"Database query error: {str(e)}"
        logger.error(error_msg)
        return error_msg


def save_data_to_database_deprecated(data: List[Dict], table_name: str, thread_id: str) -> str:
    """
    Save data to a table in the session-specific database.
    
    This tool allows you to store data in the session database for later analysis.
    The data will replace any existing table with the same name.
    
    Args:
        data: List of dictionaries containing the data to save
        table_name: Name of the table to create/replace
        thread_id: The thread ID for the current session
        
    Returns:
        Success or error message
        
    Example:
        data = [{"name": "Alice", "age": 30}, {"name": "Bob", "age": 25}]
        table_name = "users"
    """
    try:
        # Get or create the database handler for this session
        db_handler = TemporaryDatabaseHandler.get_or_create(thread_id)
        
        # Write the data
        success = db_handler.write_data(data, table_name)
        
        if success:
            return f"Successfully saved {len(data)} rows to table '{table_name}'"
        else:
            return f"Failed to save data to table '{table_name}'"
            
    except Exception as e:
        error_msg = f"Error saving data: {str(e)}"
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
    try:
        db_handler = TemporaryDatabaseHandler.get_or_create(thread_id)
        return db_handler.write_data(json_data, table_name)
    except Exception as e:
        logger.error(f"Error storing downloaded data: {e}")
        return False