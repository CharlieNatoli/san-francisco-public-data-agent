"""
Tests for query_session_database tool.
"""
import pytest
import tempfile
import os
from unittest.mock import patch

from src.tools.query_database import query_session_database, store_downloaded_data
from src.database.temporary_database_handler import TemporaryDatabaseHandler
from src.tests.conftest import SAMPLE_DATASET_JSON


class TestQuerySessionDatabase:
    """Test cases for query_session_database tool."""

    @pytest.fixture
    def test_thread_id(self):
        """Generate unique thread ID for each test."""
        return f"test_thread_{os.getpid()}_{id(self)}"

    @pytest.fixture 
    def populated_database(self, test_thread_id):
        """Create and populate a test database."""
        # Store test data
        success = store_downloaded_data(SAMPLE_DATASET_JSON, "housing_data", test_thread_id)
        assert success, "Failed to populate test database"
        
        yield test_thread_id
        
        # Cleanup
        TemporaryDatabaseHandler.cleanup_session(test_thread_id)

    def test_successful_query(self, populated_database):
        """Test successful SQL query execution."""
        thread_id = populated_database
        state = {"thread_id": thread_id}
        
        # Execute query
        result = query_session_database.invoke({
            "query": "SELECT * FROM housing_data",
            "state": state
        })
        
        # Verify result structure
        assert isinstance(result, dict)
        assert "results" in result
        assert "toolDisplayQuery" in result
        assert "row_count" in result
        
        # Verify data
        assert result["row_count"] == 3
        assert len(result["results"]) == 3
        assert result["toolDisplayQuery"] == "SELECT * FROM housing_data"
        
        # Verify data content
        first_row = result["results"][0]
        assert "year" in first_row
        assert "units_produced" in first_row

    def test_aggregation_query(self, populated_database):
        """Test SQL aggregation queries."""
        thread_id = populated_database
        state = {"thread_id": thread_id}
        
        # Execute aggregation query
        result = query_session_database.invoke({
            "query": "SELECT COUNT(*) as total_records, SUM(units_produced) as total_units FROM housing_data",
            "state": state
        })
        
        # Verify aggregation results
        assert result["row_count"] == 1
        row = result["results"][0]
        assert row["total_records"] == 3
        assert row["total_units"] == 3245 + 2890 + 2134  # Sum from sample data

    def test_where_clause_query(self, populated_database):
        """Test queries with WHERE clauses."""
        thread_id = populated_database
        state = {"thread_id": thread_id}
        
        # Execute filtered query
        result = query_session_database.invoke({
            "query": "SELECT * FROM housing_data WHERE year = '2022'",
            "state": state
        })
        
        # Verify filtering worked
        assert result["row_count"] == 1
        assert result["results"][0]["year"] == "2022"
        assert result["results"][0]["units_produced"] == 3245

    def test_query_nonexistent_table(self, test_thread_id):
        """Test querying a table that doesn't exist."""
        state = {"thread_id": test_thread_id}
        
        # Execute query on nonexistent table
        result = query_session_database.invoke({
            "query": "SELECT * FROM nonexistent_table",
            "state": state
        })
        
        # Should return error message
        assert isinstance(result, str)
        assert "Query error" in result or "no such table" in result.lower()

    def test_invalid_sql_syntax(self, populated_database):
        """Test handling of invalid SQL syntax."""
        thread_id = populated_database
        state = {"thread_id": thread_id}
        
        # Execute malformed query
        result = query_session_database.invoke({
            "query": "SELCT * FORM housing_data",  # Typos
            "state": state
        })
        
        # Should return error message
        assert isinstance(result, str)
        assert "Query error" in result

    def test_create_view(self, populated_database):
        """Test creating and querying views."""
        thread_id = populated_database
        state = {"thread_id": thread_id}
        
        # Create view
        result = query_session_database.invoke({
            "query": "CREATE VIEW recent_housing AS SELECT * FROM housing_data WHERE year >= '2021'",
            "state": state
        })
        
        # Verify view creation response
        assert isinstance(result, dict)
        assert "message" in result
        assert "View 'recent_housing' created successfully" in result["message"]
        assert result["row_count"] == 2  # 2021 and 2022 data
        assert result["toolDisplayQuery"] == "SELECT * FROM recent_housing"
        
        # Verify view contents
        view_results = result["results"]
        assert len(view_results) == 2
        years = [row["year"] for row in view_results]
        assert "2021" in years and "2022" in years
        assert "2020" not in years

    def test_create_temp_view(self, populated_database):
        """Test creating temporary views."""
        thread_id = populated_database
        state = {"thread_id": thread_id}
        
        # Create temporary view
        result = query_session_database.invoke({
            "query": "CREATE TEMP VIEW affordable_summary AS SELECT year, affordable_units FROM housing_data",
            "state": state
        })
        
        # Verify temp view creation
        assert isinstance(result, dict)
        assert "affordable_summary" in result["message"]
        assert result["row_count"] == 3
        
        # Verify temp view structure
        assert all("affordable_units" in row for row in result["results"])

    def test_query_view_after_creation(self, populated_database):
        """Test that views can be queried after creation."""
        thread_id = populated_database
        state = {"thread_id": thread_id}
        
        # First, create a view
        create_result = query_session_database.invoke({
            "query": "CREATE VIEW year_summary AS SELECT year, units_produced FROM housing_data ORDER BY year DESC",
            "state": state
        })
        
        # Verify creation succeeded
        assert isinstance(create_result, dict)
        assert "year_summary" in create_result["message"]
        
        # Now query the view directly
        query_result = query_session_database.invoke({
            "query": "SELECT * FROM year_summary WHERE units_produced > 2500",
            "state": state
        })
        
        # Verify we can query the view
        assert isinstance(query_result, dict)
        assert "results" in query_result
        assert len(query_result["results"]) == 2  # 2022 and 2021 have > 2500 units
        
        # Verify ordering (DESC)
        years = [row["year"] for row in query_result["results"]]
        assert years[0] == "2022"
        assert years[1] == "2021"
        
    def test_empty_query_result(self, populated_database):
        """Test queries that return no results."""
        thread_id = populated_database
        state = {"thread_id": thread_id}
        
        # Execute query that returns no results
        result = query_session_database.invoke({
            "query": "SELECT * FROM housing_data WHERE year = '1999'",  # No data for 1999
            "state": state
        })
        
        # Verify empty result handling
        assert isinstance(result, dict)
        assert result["row_count"] == 0
        assert len(result["results"]) == 0
        assert "no results" in result["message"].lower()

    def test_large_result_truncation_few_columns(self, test_thread_id):
        """Test truncation of large result sets with few columns (should limit to 100 rows)."""
        # Create dataset with 110 rows and only 2 columns
        large_dataset = [{"id": i, "value": f"row_{i}"} for i in range(110)]
        
        # Store large dataset
        success = store_downloaded_data(large_dataset, "large_table", test_thread_id)
        assert success
        
        try:
            state = {"thread_id": test_thread_id}
            
            # Query all data
            result = query_session_database.invoke({
                "query": "SELECT * FROM large_table",
                "state": state
            })
            
            # Verify truncation to 100 rows (2 columns)
            assert result["row_count"] == 110  # Total rows
            assert len(result["results"]) == 100  # Truncated to 100
            assert "showing first 100 of 110" in result["message"].lower()
            
        finally:
            # Cleanup
            TemporaryDatabaseHandler.cleanup_session(test_thread_id)

    def test_many_columns_truncation(self, test_thread_id):
        """Test truncation with many columns (should limit to 10 rows)."""
        # Create dataset with 15 rows and 12 columns
        many_col_dataset = [{
            "col1": i, "col2": i*2, "col3": i*3, "col4": i*4,
            "col5": i*5, "col6": i*6, "col7": i*7, "col8": i*8,
            "col9": i*9, "col10": i*10, "col11": i*11, "col12": i*12
        } for i in range(15)]
        
        success = store_downloaded_data(many_col_dataset, "wide_table", test_thread_id)
        assert success
        
        try:
            state = {"thread_id": test_thread_id}
            
            # Query all data
            result = query_session_database.invoke({
                "query": "SELECT * FROM wide_table",
                "state": state
            })
            
            # Verify truncation to 10 rows (12 columns)
            assert result["row_count"] == 15  # Total rows
            assert len(result["results"]) == 10  # Truncated to 10
            assert "12 columns" in result["message"]
            assert "Restrict your query to under 10 columns if you want all the data" in result["message"]
            
        finally:
            # Cleanup
            TemporaryDatabaseHandler.cleanup_session(test_thread_id)

    def test_fifty_row_warning(self, test_thread_id):
        """Test warning message when exactly 50 rows returned."""
        # Create dataset with exactly 50 rows and few columns
        fifty_row_dataset = [{"id": i, "value": f"row_{i}"} for i in range(50)]
        
        success = store_downloaded_data(fifty_row_dataset, "fifty_table", test_thread_id)
        assert success
        
        try:
            state = {"thread_id": test_thread_id}
            
            # Query all data
            result = query_session_database.invoke({
                "query": "SELECT * FROM fifty_table",
                "state": state
            })
            
            # Verify warning message for exactly 50 rows
            assert result["row_count"] == 50
            assert len(result["results"]) == 50
            assert "50 rows returned - consider sorting if needed" in result["message"]
            
        finally:
            # Cleanup
            TemporaryDatabaseHandler.cleanup_session(test_thread_id)

    def test_missing_thread_id(self):
        """Test handling when thread_id is missing."""
        state = {}  # No thread_id
        
        # Should handle gracefully - TemporaryDatabaseHandler uses "default"
        result = query_session_database.invoke({
            "query": "SELECT 1 as test",
            "state": state
        })
        
        # Should work with default thread_id
        assert isinstance(result, dict) or isinstance(result, str)
        
        # Cleanup default session
        TemporaryDatabaseHandler.cleanup_session("default")

    def test_insert_update_delete_operations(self, populated_database):
        """Test INSERT, UPDATE, DELETE operations work correctly."""
        thread_id = populated_database
        state = {"thread_id": thread_id}
        
        # Test INSERT
        insert_result = query_session_database.invoke({
            "query": "INSERT INTO housing_data (year, units_produced, affordable_units, market_rate_units) VALUES ('2023', 4000, 1500, 2500)",
            "state": state
        })
        
        # INSERT should return empty results (DDL/DML operation)
        assert isinstance(insert_result, dict)
        assert insert_result["results"] == []
        assert insert_result["row_count"] == 0
        
        # Verify INSERT worked
        verify_insert = query_session_database.invoke({
            "query": "SELECT * FROM housing_data WHERE year = '2023'",
            "state": state
        })
        assert len(verify_insert["results"]) == 1
        assert verify_insert["results"][0]["units_produced"] == 4000
        
        # Test UPDATE
        update_result = query_session_database.invoke({
            "query": "UPDATE housing_data SET units_produced = 4500 WHERE year = '2023'",
            "state": state
        })
        
        # UPDATE should return empty results
        assert isinstance(update_result, dict)
        assert update_result["results"] == []
        
        # Verify UPDATE worked
        verify_update = query_session_database.invoke({
            "query": "SELECT units_produced FROM housing_data WHERE year = '2023'",
            "state": state
        })
        assert verify_update["results"][0]["units_produced"] == 4500
        
        # Test DELETE
        delete_result = query_session_database.invoke({
            "query": "DELETE FROM housing_data WHERE year = '2023'",
            "state": state
        })
        
        # DELETE should return empty results
        assert isinstance(delete_result, dict)
        assert delete_result["results"] == []
        
        # Verify DELETE worked
        verify_delete = query_session_database.invoke({
            "query": "SELECT * FROM housing_data WHERE year = '2023'",
            "state": state
        })
        assert len(verify_delete["results"]) == 0
        
    def test_date_handling_in_queries(self, test_thread_id):
        """Test SQLite date handling with string dates."""
        # Create data with date strings
        date_data = [
            {"id": 1, "event_date": "2022-01-15", "value": 100},
            {"id": 2, "event_date": "2022-02-20", "value": 200},
            {"id": 3, "event_date": "2021-12-10", "value": 150}
        ]
        
        success = store_downloaded_data(date_data, "date_table", test_thread_id)
        assert success
        
        try:
            state = {"thread_id": test_thread_id}
            
            # Test date filtering
            result = query_session_database.invoke({
                "query": "SELECT * FROM date_table WHERE event_date >= '2022-01-01' ORDER BY event_date",
                "state": state
            })
            
            # Verify date filtering worked
            assert result["row_count"] == 2
            dates = [row["event_date"] for row in result["results"]]
            assert dates == ["2022-01-15", "2022-02-20"]
            
        finally:
            TemporaryDatabaseHandler.cleanup_session(test_thread_id)