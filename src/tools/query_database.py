"""
Tool for querying the session-specific temporary database.
This allows the agent to analyze data that was downloaded during the chat session.
"""
from typing import Dict, List, Union, Any, Annotated
from langchain_core.tools import tool
from langgraph.prebuilt import InjectedState
from src.database import TemporaryDatabaseHandler
import logging
import re

logger = logging.getLogger(__name__)

# Type aliases for better readability
QueryResult = List[Dict[str, Any]]
QueryResponse = Union[Dict[str, Any], str]
DatabaseResult = Union[QueryResult, str]


class QueryExecutor:
    """Handles executing SQL queries on session-specific databases."""
    
    def __init__(self, query: str, state: Dict[str, Any]):
        """Initialize the query executor with query and session state."""
        self.thread_id = state.get("thread_id", "default")
        self.query = query
        self.db_handler = TemporaryDatabaseHandler.get_or_create(self.thread_id)
    
    def execute_query(self) -> QueryResponse:
        """
        Main entry point to execute a SQL query on the session database.
        
        Returns:
            Query results as dict, or error message string
        """
        try:
            # Execute query
            results = self.db_handler.query_data(self.query)
            
            # Handle error results
            if isinstance(results, str):
                return results
            
            # Handle special query types
            if self._is_view_creation_query():
                return self._handle_view_creation()
            
            # Handle regular query results
            return self._format_regular_response(results)
            
        except Exception as e:
            return self._handle_error(e)
    
    
    def _is_view_creation_query(self) -> bool:
        """Check if the query creates a view."""
        query_normalized = self.query.strip().upper()
        return (query_normalized.startswith('CREATE VIEW') or 
                query_normalized.startswith('CREATE TEMP VIEW') or 
                query_normalized.startswith('CREATE TEMPORARY VIEW'))
    
    def _handle_view_creation(self) -> Dict[str, Any]:
        """Handle view creation queries by querying the created view."""
        view_name = self._extract_view_name()
        if not view_name:
            return {"message": "View created successfully.", "results": [], "row_count": 0}
        
        view_query = f"SELECT * FROM {view_name}"
        view_results = self.db_handler.query_data(view_query)
        
        if isinstance(view_results, str):
            # Error querying view
            return {
                "message": f"View '{view_name}' created successfully.",
                "results": [],
                "toolDisplayQuery": view_query,
                "row_count": 0
            }
        
        return self._format_view_response(view_name, view_query, view_results)
    
    def _extract_view_name(self) -> str:
        """Extract view name from CREATE VIEW query."""
        view_match = re.search(r'CREATE\s+(?:TEMP(?:ORARY)?\s+)?VIEW\s+(\w+)', 
                             self.query, re.IGNORECASE)
        return view_match.group(1) if view_match else ""
    
    def _format_view_response(self, view_name: str, view_query: str, view_results: QueryResult) -> Dict[str, Any]:
        """Format the response for view creation."""
        response = {
            "message": f"View '{view_name}' created successfully. Showing contents:",
            "results": view_results,
            "toolDisplayQuery": view_query,
            "row_count": len(view_results)
        }
        
        return self._apply_result_truncation(response, view_results)
    
    def _format_regular_response(self, results: QueryResult) -> Dict[str, Any]:
        """Format response for regular SELECT queries."""
        response = {
            "results": results,
            "toolDisplayQuery": self.query,
            "row_count": len(results)
        }
        
        return self._apply_result_truncation(response, results)
    
    def _apply_result_truncation(self, response: Dict[str, Any], results: QueryResult) -> Dict[str, Any]:
        """Apply truncation logic based on column count and add appropriate messages."""
        if len(results) == 0:
            if "message" not in response:
                response["message"] = "Query executed successfully but returned no results."
            return response
        
        # Count columns in first result
        column_count = len(results[0]) if results else 0
        
        if column_count > 10:
            # More than 10 columns: limit to 10 rows
            row_limit = 10
            if len(results) > row_limit:
                response["results"] = results[:row_limit]
                if "message" in response:
                    response["message"] += f" (showing first {row_limit} of {len(results)} rows due to {column_count} columns)"
                else:
                    response["message"] = f"Results truncated. Showing first {row_limit} of {len(results)} rows due to {column_count} columns. Restrict your query to under 10 columns if you want all the data."
        else:
            # 10 or fewer columns: limit to 100 rows
            row_limit = 100
            if len(results) == 50:
                if "message" in response:
                    response["message"] += f" ({len(results)} rows returned - consider sorting if needed)"
                else:
                    response["message"] = f"{len(results)} rows returned - consider sorting if needed."
            elif len(results) > row_limit:
                response["results"] = results[:row_limit]
                if "message" in response:
                    response["message"] += f" (showing first {row_limit} of {len(results)} rows)"
                else:
                    response["message"] = f"Results truncated. Showing first {row_limit} of {len(results)} rows."
        
        return response
    
    def _handle_error(self, error: Exception) -> str:
        """Handle exceptions and return error message."""
        error_msg = f"Database query error: {str(error)}"
        logger.error(error_msg)
        return error_msg


@tool
def query_session_database(query: str, state: Annotated[Dict[str, Any], InjectedState]) -> QueryResponse:
    """
    Execute a SQL query on the session-specific SQLite database.

    This tool allows you to query data that was downloaded and stored
    in this chat session. Each session has its own isolated database.

    IMPORTANT SQLite-SPECIFIC LIMITATIONS:

    Date Handling:
    - Dates are stored as ISO-format strings (YYYY-MM-DD or YYYY-MM-DD HH:MM:SS)
    - Use strftime() for date operations: strftime('%Y-%m', date_column) for year-month
    - No native DATE type - compare dates as strings or use date functions
    - Common: date('now'), datetime('now'), julianday() for date calculations

    Type System Gotchas:
    - Integer division by default: 5/2 returns 2, not 2.5. Use 5.0/2 or CAST(5 AS REAL)/2
    - No BOOLEAN type: Use 0/1 integers. TRUE/FALSE keywords work but stored as 1/0
    - NULL concatenation: 'hello' || NULL returns NULL (use COALESCE if needed)

    Missing Functions (with workarounds):
    - No MEDIAN(): Calculate using:
    SELECT AVG(value) FROM (
        SELECT value FROM table ORDER BY value 
        LIMIT 2 - (SELECT COUNT(*) FROM table) % 2 
        OFFSET (SELECT (COUNT(*) - 1) / 2 FROM table)
    )
    - No STDDEV()/VARIANCE(): Calculate manually:
    SELECT SQRT(AVG((value - (SELECT AVG(value) FROM table)) * 
                (value - (SELECT AVG(value) FROM table)))) as stddev FROM table
    - No PIVOT/UNPIVOT: Use CASE statements with GROUP BY:
    SELECT category,
        SUM(CASE WHEN month = '01' THEN amount END) as jan,
        SUM(CASE WHEN month = '02' THEN amount END) as feb
    FROM sales GROUP BY category
    - No regexp by default: Use LIKE patterns (% and _) or GLOB for pattern matching
    - No IF(): Use CASE WHEN condition THEN result ELSE other END
    - No CONCAT(): Use || operator for string concatenation

    Join Limitations:
    - No RIGHT JOIN: Rewrite as LEFT JOIN with tables swapped
    - No FULL OUTER JOIN: Use UNION of LEFT and RIGHT joins
    - Limited concurrent writes (single writer at a time)

    Table Names:
    - table names must be in quotes for SQL lite. 

    VIEWS FOR COMPLEX ANALYSIS:
    Creating views is encouraged for multi-step analysis:
    - Simplify complex queries: CREATE VIEW summary AS SELECT ...
    - Create reusable transformations: CREATE TEMP VIEW monthly_metrics AS ...
    - Views are read-only but perfect for intermediate analytical steps
    - Temporary views (CREATE TEMP VIEW) exist only for this session

    TEMPORARY TABLES FOR DATA MANIPULATION:
    Use temporary tables when you need to:
    - Store intermediate results: CREATE TEMP TABLE results AS SELECT ...
    - Build results incrementally with INSERT/UPDATE operations
    - Cache expensive calculations for reuse

    Args:
        query: SQL query to execute

    Returns:
        Query results as a list of dictionaries, or an error message if the query fails
    """
    executor = QueryExecutor(query, state)
    return executor.execute_query()


# Helper function for the agent to use when downloading data
def store_downloaded_data(json_data: Union[QueryResult, Dict[str, Any]], table_name: str, thread_id: str) -> bool:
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
    db_handler = TemporaryDatabaseHandler.get_or_create(thread_id)
    return db_handler.write_data(json_data, table_name)