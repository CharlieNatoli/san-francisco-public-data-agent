"""
Tests for download_dataset tool.
"""
import pytest
import json

from unittest.mock import patch, MagicMock

from src.tools.dowload_dataset import download_dataset
from src.tests.conftest import SAMPLE_DATASET_JSON


class TestDownloadDataset:
    """Test cases for download_dataset tool."""

    @patch('src.tools.dowload_dataset.TemporaryDatabaseHandler')
    @patch('src.tools.dowload_dataset.get_dataset_row_count')
    @patch('src.tools.dowload_dataset.download_single_batch')
    def test_successful_download_and_storage(self, mock_download_batch, mock_get_count, mock_db_handler, sample_state, sample_config):
        """Test successful dataset download and database storage with producer-consumer pattern."""
        # Setup mocks
        mock_get_count.return_value = 3  # Small dataset
        mock_download_batch.return_value = SAMPLE_DATASET_JSON  # Return all data in first batch
        
        # Mock database handler
        mock_db_instance = MagicMock()
        mock_db_handler.get_or_create.return_value = mock_db_instance
        mock_db_instance.conn = MagicMock()
        
        # Execute
        result = download_dataset.invoke({
            "dataset_id": "abc123",
            "dataset_name": "housing_data",
            "state": sample_state,
            "config": sample_config
        })
        
        # Verify result structure
        assert isinstance(result, dict)
        assert result["n_rows"] == 3
        assert result["n_columns"] == 5  # year, units_produced, affordable_units, market_rate_units, date_completed
        assert result["dataset_name"] == "housing_data"
        assert result["sql_ready"] is True
        assert "✅" in result["database_status"]
        assert result["toolDisplayQuery"] == "SELECT * FROM housing_data"
        assert result["producer_consumer_pattern"] is True
        
        # Verify API calls
        mock_get_count.assert_called_once_with("abc123", True)
        mock_download_batch.assert_called_with("abc123", 0, 5000, True)  # First batch
        
        # Verify database handler was created
        mock_db_handler.get_or_create.assert_called_once_with("test_thread_123")

    @patch('src.tools.dowload_dataset.store_downloaded_data')
    @patch('src.tools.dowload_dataset.download_dataset_from_api')
    def test_api_download_failure(self, mock_download_api, mock_store_data, sample_state, sample_config):
        """Test handling of API download failures."""
        # Setup mock to raise exception
        mock_download_api.side_effect = Exception("HTTP 404 Not Found")
        
        # Execute and verify exception propagates
        with pytest.raises(Exception, match="HTTP 404 Not Found"):
            download_dataset.invoke({
                "dataset_id": "nonexistent",
                "dataset_name": "test_data", 
                "state": sample_state,
                "config": sample_config
            })
        
        # Store should not be called if download fails
        mock_store_data.assert_not_called()

    @patch('src.tools.dowload_dataset.store_downloaded_data')
    @patch('src.tools.dowload_dataset.download_dataset_from_api')
    def test_database_storage_failure(self, mock_download_api, mock_store_data, sample_state, sample_config):
        """Test handling of database storage failures."""
        # Setup mocks
        mock_download_api.return_value = ("abc123", SAMPLE_DATASET_JSON)
        mock_store_data.return_value = False  # Storage fails
        
        # Execute
        result = download_dataset.invoke({
            "dataset_id": "abc123",
            "dataset_name": "test_data",
            "state": sample_state,
            "config": sample_config
        })
        
        # Verify result indicates failure
        # Note: Current implementation sets sql_ready based on thread_id presence, not storage success
        assert result["sql_ready"] is True  # thread_id exists, even though storage failed
        assert "❌" in result["database_status"]
        assert "Failed to save data" in result["database_status"]
        # toolDisplayQuery is still set even when storage fails
        assert result["toolDisplayQuery"] == "SELECT * FROM test_data"

    @patch('src.tools.dowload_dataset.store_downloaded_data') 
    @patch('src.tools.dowload_dataset.download_dataset_from_api')
    def test_missing_thread_id(self, mock_download_api, mock_store_data, sample_config):
        """Test handling when thread_id is missing from state."""
        # Setup mocks
        mock_download_api.return_value = ("abc123", SAMPLE_DATASET_JSON)
        
        # Execute with state missing thread_id
        result = download_dataset.invoke({
            "dataset_id": "abc123", 
            "dataset_name": "test_data",
            "state": {},  # No thread_id
            "config": sample_config
        })
        
        # Verify result - Note: code defaults to "default" thread_id when missing
        assert result["sql_ready"] is True  # defaults to "default" thread_id
        assert "✅" in result["database_status"]  # Storage succeeds with default thread_id
        
        # Store IS called with default thread_id
        mock_store_data.assert_called_once()

    @patch('src.tools.dowload_dataset.store_downloaded_data')
    @patch('src.tools.dowload_dataset.download_dataset_from_api')
    def test_empty_dataset(self, mock_download_api, mock_store_data, sample_state, sample_config):
        """Test handling of empty datasets."""
        # Setup mocks
        mock_download_api.return_value = ("abc123", [])  # Empty dataset
        mock_store_data.return_value = True
        
        # Execute
        result = download_dataset.invoke({
            "dataset_id": "abc123",
            "dataset_name": "empty_data",
            "state": sample_state,
            "config": sample_config  
        })
        
        # Verify result handles empty data
        assert result["n_rows"] == 0
        assert result["n_columns"] == 0
        assert result["sql_ready"] is True
        assert result["shape"] == "0 rows × 0 columns"

    @patch('src.tools.dowload_dataset.store_downloaded_data')
    @patch('src.tools.dowload_dataset.download_dataset_from_api')
    def test_json_flattening_via_download(self, mock_download_api, mock_store_data, sample_state, sample_config):
        """Test JSON column flattening functionality via download_dataset."""
        # Create test data with nested JSON
        nested_data = [
            {
                "id": 1,
                "name": "Test",
                "metadata": {
                    "category": "A",
                    "tags": ["tag1", "tag2"],
                    "details": {"nested": "value"}
                }
            },
            {
                "id": 2, 
                "name": "Test2",
                "metadata": {
                    "category": "B",
                    "tags": ["tag3"]
                }
            }
        ]
        
        # Setup mocks
        mock_download_api.return_value = ("test123", nested_data)
        mock_store_data.return_value = True
        
        # Execute download which will process JSON flattening
        result = download_dataset.invoke({
            "dataset_id": "test123",
            "dataset_name": "json_test",
            "state": sample_state,
            "config": sample_config
        })
        
        # Verify processing succeeded
        assert result["n_rows"] == 2
        assert result["sql_ready"] is True
        
        # Verify stored data has flattened structure
        stored_args = mock_store_data.call_args
        stored_data = stored_args[0][0]  # First argument is the data
        
        # Check that nested metadata was flattened
        first_row = stored_data[0]
        assert "metadata_category" in first_row
        assert "metadata_tags" in first_row
        assert "metadata_details" in first_row
        
        # Verify flattened values
        assert first_row["metadata_category"] == "A"
        
        # Verify nested objects became JSON strings
        tags_0 = json.loads(first_row["metadata_tags"])
        assert tags_0 == ["tag1", "tag2"]
        
        details_0 = json.loads(first_row["metadata_details"])
        assert details_0 == {"nested": "value"}

    @patch('src.tools.dowload_dataset.store_downloaded_data')
    @patch('src.tools.dowload_dataset.download_dataset_from_api')
    def test_date_column_processing(self, mock_download_api, mock_store_data, sample_state, sample_config):
        """Test that date columns are properly formatted for SQLite."""
        # Setup mocks with date data
        date_data = [
            {"id": 1, "created_at": "2022-01-01T10:30:00.000", "name": "Test"}
        ]
        mock_download_api.return_value = ("abc123", date_data)
        mock_store_data.return_value = True
        
        # Execute
        result = download_dataset.invoke({
            "dataset_id": "abc123",
            "dataset_name": "date_data",
            "state": sample_state,
            "config": sample_config
        })
        
        # Verify processing occurred
        assert result["n_rows"] == 1
        assert result["sql_ready"] is True
        
        # Verify stored data has formatted dates
        stored_args = mock_store_data.call_args
        stored_data = stored_args[0][0]
        
        # Date should be formatted as string for SQLite compatibility
        assert isinstance(stored_data[0]["created_at"], str)
        # Should match SQLite datetime format
        assert "2022-01-01" in stored_data[0]["created_at"]


class TestProducerConsumerIntegration:
    """Integration tests for producer-consumer pattern."""
    
    @patch('src.tools.dowload_dataset.TemporaryDatabaseHandler')
    @patch('src.tools.dowload_dataset.get_dataset_row_count')
    @patch('src.tools.dowload_dataset.download_single_batch')
    def test_producer_consumer_multiple_batches(self, mock_download_batch, mock_get_count, mock_db_handler, sample_state, sample_config):
        """Test producer-consumer pattern with multiple batches (small batch size for testing)."""
        # Setup test data across multiple batches
        batch_0 = [{"id": 1, "name": "Item 1"}, {"id": 2, "name": "Item 2"}]
        batch_1 = [{"id": 3, "name": "Item 3"}, {"id": 4, "name": "Item 4"}]
        batch_2 = [{"id": 5, "name": "Item 5"}]
        batch_3 = []  # Empty batch signals end of data
        
        # Mock total row count - needs to be large enough to trigger multiple batches
        mock_get_count.return_value = 15000  # This will trigger (15000 + 5000 - 1) // 5000 = 3 batches
        
        # Mock batch downloads based on batch number
        def mock_batch_side_effect(dataset_id, batch_num, batch_size, verbose):
            batch_map = {0: batch_0, 1: batch_1, 2: batch_2, 3: batch_3}
            return batch_map.get(batch_num, [])
        
        mock_download_batch.side_effect = mock_batch_side_effect
        
        # Mock database handler
        mock_db_instance = MagicMock()
        mock_db_handler.get_or_create.return_value = mock_db_instance
        mock_db_instance.conn = MagicMock()
        
        # Track database writes to verify sequential processing
        write_calls = []
        def track_to_sql(*args, **kwargs):
            # args[0] is table_name, kwargs contains if_exists
            write_calls.append(kwargs.get('if_exists', 'unknown'))
        
        mock_db_instance.conn.to_sql = MagicMock()
        # Mock pandas to_sql call in _write_batch_to_db
        with patch('pandas.DataFrame.to_sql', side_effect=track_to_sql):
            # Execute
            result = download_dataset.invoke({
                "dataset_id": "test123",
                "dataset_name": "multi_batch_data",
                "state": sample_state,
                "config": sample_config
            })
        
        # Verify final result
        assert result["n_rows"] == 5  # All rows processed
        assert result["n_columns"] == 2  # id, name
        assert result["dataset_name"] == "multi_batch_data"
        assert result["producer_consumer_pattern"] is True
        assert result["total_rows_in_dataset"] == 15000
        
        # Verify API calls - should call get_count once and download batches 0,1,2
        mock_get_count.assert_called_once_with("test123", True)
        assert mock_download_batch.call_count >= 3  # At least batches 0,1,2
        
        # Verify batch calls in sequence
        expected_calls = [
            (("test123", 0, 5000, True),),
            (("test123", 1, 5000, True),),
            (("test123", 2, 5000, True),),
        ]
        actual_calls = mock_download_batch.call_args_list[:3]
        for expected, actual in zip(expected_calls, actual_calls):
            assert actual[0] == expected[0]
        
        # Verify database writes were sequential (replace, then append, append)
        assert len(write_calls) == 3
        assert write_calls[0] == 'replace'  # First batch creates table
        assert write_calls[1] == 'append'   # Second batch appends
        assert write_calls[2] == 'append'   # Third batch appends
    
    @patch('src.tools.dowload_dataset.TemporaryDatabaseHandler')
    @patch('src.tools.dowload_dataset.get_dataset_row_count') 
    @patch('src.tools.dowload_dataset.download_single_batch')
    def test_producer_consumer_early_termination(self, mock_download_batch, mock_get_count, mock_db_handler, sample_state, sample_config):
        """Test that producer-consumer pattern terminates early when hitting row limit."""
        # Setup large dataset that would exceed our 75K limit
        mock_get_count.return_value = 100000  # Large dataset
        
        # Create 2 batches that together exceed limit
        batch_data = [{"id": i, "data": f"item_{i}"} for i in range(5000)]  # Full 5K batch
        
        def create_batch(batch_num):
            if batch_num < 2:  # Return 2 full batches (10K rows)
                return batch_data
            return []  # Empty after that
        
        mock_download_batch.side_effect = lambda dataset_id, batch_num, batch_size, verbose: create_batch(batch_num)
        
        # Mock database handler
        mock_db_instance = MagicMock()
        mock_db_handler.get_or_create.return_value = mock_db_instance
        mock_db_instance.conn = MagicMock()
        
        with patch('pandas.DataFrame.to_sql'):
            # Execute
            result = download_dataset.invoke({
                "dataset_id": "large123",
                "dataset_name": "large_data",
                "state": sample_state,
                "config": sample_config
            })
        
        # Verify result
        assert result["n_rows"] == 10000  # 2 batches * 5000 rows each
        assert result["producer_consumer_pattern"] is True
        assert result["hit_max_limit"] is True  # Should detect this is a large dataset
        assert result["total_rows_in_dataset"] == 100000
        assert "missing_rows" in result
        assert result["missing_rows"] == 25000  # 75K limit - 10K processed (since we say we hit the 75K limit)
        
        # Should have called get_count and downloaded at least 2 batches
        mock_get_count.assert_called_once_with("large123", True)  # verbose defaults to True
        assert mock_download_batch.call_count >= 2  # Downloaded at least 2 batches
        
        # Verify proper database creation
        mock_db_handler.get_or_create.assert_called_once_with("test_thread_123")