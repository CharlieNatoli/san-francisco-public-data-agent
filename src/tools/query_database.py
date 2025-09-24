"""
Tool for querying the session-specific temporary database.
This allows the agent to analyze data that was downloaded during the chat session.
"""
from typing import Dict, List, Union, Any, Annotated
from langchain_core.tools import tool
from langgraph.prebuilt import InjectedState
from src.database import TemporaryDatabaseHandler
from src.utils.logger import log
import logging

logger = logging.getLogger(__name__)


@tool
def query_session_database(query: str, state: Annotated[dict, InjectedState]) -> Union[List[Dict], str]:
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


    # Examples:
    #     Basic queries:
    #     - "SELECT * FROM sales_data LIMIT 5"
    #     - "SELECT COUNT(*) as total FROM customers"
    #     - "SELECT product, SUM(revenue) as total_revenue FROM sales GROUP BY product"
        
    #     Date handling:
    #     - "SELECT * FROM orders WHERE order_date >= '2024-01-01'"
    #     - "SELECT strftime('%Y-%m', sale_date) as month, SUM(amount) FROM sales GROUP BY month"
    #     - "SELECT julianday('now') - julianday(created_at) as days_ago FROM events"
        
    #     Statistical calculations without built-in functions:
    #     - "SELECT AVG(amount) as mean, 
    #     MIN(amount) as min, MAX(amount) as max FROM sales"
    #     - "SELECT SQRT(AVG((value - (SELECT AVG(value) FROM data)) * 
    #                     (value - (SELECT AVG(value) FROM data)))) as std_dev FROM data"
        
    #     Pivot-style query using CASE:
    #     - "SELECT product,
    #     SUM(CASE WHEN quarter = 'Q1' THEN revenue END) as Q1,
    #     SUM(CASE WHEN quarter = 'Q2' THEN revenue END) as Q2,
    #     SUM(CASE WHEN quarter = 'Q3' THEN revenue END) as Q3,
    #     SUM(CASE WHEN quarter = 'Q4' THEN revenue END) as Q4
    #     FROM quarterly_sales GROUP BY product"
        
    #     Using views for complex analysis:
    #     - "CREATE VIEW customer_summary AS 
    #     SELECT customer_id, COUNT(*) as orders, SUM(total) as lifetime_value 
    #     FROM orders GROUP BY customer_id"
    #     - "CREATE TEMP VIEW recent_sales AS 
    #     SELECT * FROM sales WHERE sale_date >= date('now', '-30 days')"
        
    #     Pattern matching without regex:
    #     - "SELECT * FROM products WHERE name LIKE '%phone%'"  -- contains 'phone'
    #     - "SELECT * FROM users WHERE email GLOB '*@gmail.com'" -- ends with @gmail.com
        
    #     Conditional logic with CASE WHEN:
    #     - "SELECT name,
    #     CASE WHEN age < 18 THEN 'Minor'
    #             WHEN age < 65 THEN 'Adult'
    #             ELSE 'Senior' END as age_group
    #     FROM users"
 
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
        
        # Check if the query created a view
        query_normalized = query.strip().upper()
        if query_normalized.startswith('CREATE VIEW') or query_normalized.startswith('CREATE TEMP VIEW') or query_normalized.startswith('CREATE TEMPORARY VIEW'):
            # Extract view name from the query
            import re
            view_match = re.search(r'CREATE\s+(?:TEMP(?:ORARY)?\s+)?VIEW\s+(\w+)', query, re.IGNORECASE)
            if view_match:
                view_name = view_match.group(1)
                # Query the view to return its contents
                view_query = f"SELECT * FROM {view_name}"
                view_results = db_handler.query_data(view_query)
                
                if isinstance(view_results, str):
                    # If error querying view, still report success but note the issue
                    response = {
                        "message": f"View '{view_name}' created successfully.",
                        "results": [],
                        "toolDisplayQuery": view_query,
                        "row_count": 0
                    }
                else:
                    response = {
                        "message": f"View '{view_name}' created successfully. Showing contents:",
                        "results": view_results[:20] if len(view_results) > 20 else view_results,
                        "toolDisplayQuery": view_query,
                        "row_count": len(view_results)
                    }
                    if len(view_results) > 20:
                        response["message"] += f" (showing first 20 of {len(view_results)} rows)"
                
                return response
        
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
    verbose = True  # Default verbose for store_downloaded_data since it doesn't have state
    log("🗄️ DB Handler initialized", verbose)
    return db_handler.write_data(json_data, table_name) 