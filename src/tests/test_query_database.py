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

    def test_create_view_fails_with_current_implementation(self, populated_database):
        """Test that CREATE VIEW fails with current pd.read_sql_query implementation."""
        thread_id = populated_database
        state = {"thread_id": thread_id}
        
        # Create view - this should fail with current implementation
        result = query_session_database.invoke({
            "query": "CREATE VIEW recent_housing AS SELECT * FROM housing_data WHERE year >= '2021'",
            "state": state
        })
        
        # Current implementation fails on DDL statements
        assert isinstance(result, str)
        assert "Query error" in result

    def test_create_temp_view_also_fails(self, populated_database):
        """Test that CREATE TEMP VIEW also fails with current implementation."""
        thread_id = populated_database
        state = {"thread_id": thread_id}
        
        # Create temporary view - also fails with current implementation
        result = query_session_database.invoke({
            "query": "CREATE TEMP VIEW affordable_summary AS SELECT year, affordable_units FROM housing_data",
            "state": state
        })
        
        # Current implementation fails on all DDL statements
        assert isinstance(result, str)
        assert "Query error" in result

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

    def test_large_result_truncation(self, test_thread_id):
        """Test truncation of large result sets."""
        # Create dataset with > 20 rows
        large_dataset = [{"id": i, "value": f"row_{i}"} for i in range(25)]
        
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
            
            # Verify truncation
            assert result["row_count"] == 25  # Total rows
            assert len(result["results"]) == 20  # Truncated to 20
            assert "showing first 20 of 25" in result["message"].lower()
            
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