import pandas as pd 
from typing import Annotated, Dict, List
import json

from src.utils.sf_open_data_api import download_single_batch, get_dataset_row_count
from concurrent.futures import ThreadPoolExecutor, as_completed
import time
from langchain.tools import tool
from langgraph.prebuilt import InjectedState
from src.utils.logger import log 
from langchain_core.runnables import RunnableConfig
from src.database import TemporaryDatabaseHandler


class DatasetDownloader:
    """Handles streaming download and storage of datasets from SF Open Data Portal."""
    
    def __init__(self, thread_id: str, verbose: bool = True):
        """Initialize downloader with session configuration."""
        self.thread_id = thread_id
        self.verbose = verbose
        self.db_handler = TemporaryDatabaseHandler.get_or_create(thread_id)
    
    def download_and_store(self, dataset_id: str, dataset_name: str) -> Dict:
        """Main entry point for downloading and storing datasets."""
        total_rows = get_dataset_row_count(dataset_id, self.verbose)
        return self._download_streaming(dataset_id, dataset_name, total_rows)
    
    def _get_total_row_count(self, dataset_id: str) -> int:
        """Get total row count from API."""
        return get_dataset_row_count(dataset_id, self.verbose)
    
    def _download_streaming(self, dataset_id: str, dataset_name: str, total_rows: int) -> Dict:
        """Download dataset using producer-consumer pattern with bounded memory."""
        log(f"📊 Using producer-consumer pattern for memory-efficient parallel download", self.verbose)
        
        MAX_ROWS = 75000
        BATCH_SIZE = 5000
        max_batches = min((MAX_ROWS + BATCH_SIZE - 1) // BATCH_SIZE, 
                         (total_rows + BATCH_SIZE - 1) // BATCH_SIZE if total_rows else 15)
        
        # Process batches using producer-consumer pattern
        result = self._producer_consumer_download(dataset_id, dataset_name, max_batches, total_rows)
        
        return self._build_success_response(
            result['total_processed'], result['columns'], dataset_id, 
            dataset_name, result['storage_success'], result['hit_max_limit'], total_rows
        )
    
    def _producer_consumer_download(self, dataset_id: str, dataset_name: str, 
                                  max_batches: int, total_rows: int) -> Dict:
        """True producer-consumer pattern with bounded buffer."""
        MAX_ROWS = 75000
        BATCH_SIZE = 5000
        MAX_IN_FLIGHT = 3  # Maximum batches to download ahead
        
        total_processed = 0
        all_columns = set()
        storage_success = True
        hit_max_limit = False
        
        # Small buffer for completed but unprocessed batches
        completed_batches = {}  # batch_num -> batch_data
        
        start_time = time.time()
        
        with ThreadPoolExecutor(max_workers=4) as executor:
            # Track active download futures
            active_futures = {}  # future -> batch_num
            next_batch_to_download = 0
            next_batch_to_process = 0
            
            # Initially submit only MAX_IN_FLIGHT downloads
            for i in range(min(MAX_IN_FLIGHT, max_batches)):
                future = executor.submit(download_single_batch, dataset_id, i, BATCH_SIZE, self.verbose)
                active_futures[future] = i
                next_batch_to_download = i + 1
            
            # Process downloads as they complete
            while active_futures or completed_batches:
                # Wait for at least one download to complete
                if active_futures:
                    done_futures = []
                    for future in as_completed(active_futures):
                        batch_num = active_futures[future]
                        batch_data = future.result()
                        
                        # Store completed batch
                        completed_batches[batch_num] = batch_data
                        done_futures.append(future)
                        
                        # Only wait for one completion per iteration
                        break
                    
                    # Remove completed futures
                    for future in done_futures:
                        del active_futures[future]
                
                # Process consecutive batches that are ready
                while next_batch_to_process in completed_batches:
                    batch_to_process = completed_batches.pop(next_batch_to_process)
                    
                    # Stop if we get empty batch (end of data)
                    if not batch_to_process:
                        # Cancel remaining downloads
                        for future in active_futures:
                            future.cancel()
                        active_futures.clear()
                        break
                    
                    # Process and write this batch
                    try:
                        processed_data, columns = self._process_single_batch(batch_to_process)
                        all_columns.update(columns)
                        
                        # Trim batch if it would exceed 75K limit
                        if total_processed + len(processed_data) > MAX_ROWS:
                            excess = (total_processed + len(processed_data)) - MAX_ROWS
                            processed_data = processed_data[:-excess]
                            hit_max_limit = True
                        
                        # Write to database - first batch creates table, others append
                        if next_batch_to_process == 0:
                            success = self._write_batch_to_db(processed_data, dataset_name, 'replace')
                        else:
                            success = self._write_batch_to_db(processed_data, dataset_name, 'append')
                        
                        if not success:
                            storage_success = False
                            # Cancel remaining downloads
                            for future in active_futures:
                                future.cancel()
                            active_futures.clear()
                            break
                        
                        total_processed += len(processed_data)
                        
                        # Check if we've reached the limit
                        if total_processed >= MAX_ROWS:
                            hit_max_limit = True
                            # Cancel remaining downloads
                            for future in active_futures:
                                future.cancel()
                            active_futures.clear()
                            break
                            
                    except Exception as e:
                        log(f"❌ Failed to process batch {next_batch_to_process}: {e}", self.verbose)
                        storage_success = False
                        # Cancel remaining downloads
                        for future in active_futures:
                            future.cancel()
                        active_futures.clear()
                        break
                    
                    next_batch_to_process += 1
                    
                    # Submit next download to maintain MAX_IN_FLIGHT
                    if (next_batch_to_download < max_batches and 
                        len(active_futures) + len(completed_batches) < MAX_IN_FLIGHT and
                        total_processed < MAX_ROWS):
                        future = executor.submit(download_single_batch, dataset_id, 
                                                next_batch_to_download, BATCH_SIZE, self.verbose)
                        active_futures[future] = next_batch_to_download
                        next_batch_to_download += 1
                
                # If we can't process anything and buffer is full, wait before downloading more
                if (next_batch_to_process not in completed_batches and 
                    len(completed_batches) >= MAX_IN_FLIGHT):
                    log(f"📊 Waiting for batch {next_batch_to_process} to be ready...", self.verbose)
        
        # Check if we hit the limit based on total rows
        if total_rows and total_rows > MAX_ROWS:
            hit_max_limit = True
        
        elapsed = time.time() - start_time
        log(f"📊✅ Producer-consumer download complete: {total_processed:,} rows in {elapsed:.1f} seconds", self.verbose)
        
        return {
            'total_processed': total_processed,
            'columns': list(all_columns),
            'storage_success': storage_success,
            'hit_max_limit': hit_max_limit
        }
    
    def _process_single_batch(self, batch: List[Dict]) -> tuple[List[Dict], List[str]]:
        """Process a single batch of data."""
        batch_df = pd.DataFrame(batch)
        batch_df = self._flatten_json_columns(batch_df)
        batch_df = self._convert_datetime_columns(batch_df)
        
        return batch_df.to_dict('records'), batch_df.columns.tolist()
    
    def _write_batch_to_db(self, data: List[Dict], table_name: str, if_exists: str) -> bool:
        """Write a batch to database using existing write_data method."""
        try:
            # Convert to DataFrame and write using existing method
            df = pd.DataFrame(data)
            df.to_sql(table_name, self.db_handler.conn, if_exists=if_exists, index=False)
            log(f"📊 Wrote {len(data)} rows to table '{table_name}' ({if_exists})", self.verbose)
            return True
        except Exception as e:
            log(f"❌ Failed to write batch to database: {e}", self.verbose)
            return False
    
    def _convert_datetime_columns(self, df: pd.DataFrame) -> pd.DataFrame:
        """Convert datetime columns to SQLite-compatible format."""
        for col in df.columns:
            if pd.api.types.is_datetime64_any_dtype(df[col]):
                df[col] = df[col].dt.strftime('%Y-%m-%d %H:%M:%S').where(
                    df[col].notna(), None
                )
        return df
    
    def _flatten_json_columns(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Flatten JSON/dict columns in a DataFrame. 
        Goes 1 level deep - deeper nesting gets json.dumps.
        """
        df_copy = df.copy()
        
        for col in df_copy.columns:
            if not self._column_contains_dicts(df_copy[col]):
                continue
                
            new_columns = self._extract_nested_values(df_copy[col], col)
            
            # Add new columns to DataFrame
            for new_col_name, values in new_columns.items():
                df_copy[new_col_name] = values
            
            # Drop the original column
            df_copy = df_copy.drop(columns=[col])
        
        return df_copy
    
    def _column_contains_dicts(self, column: pd.Series) -> bool:
        """Check if a column contains dictionary objects."""
        sample_values = column.dropna().head(10)
        if len(sample_values) == 0:
            return False
        return any(isinstance(val, dict) for val in sample_values)
    
    def _extract_nested_values(self, column: pd.Series, col_name: str) -> Dict[str, List]:
        """Extract nested values from a column of dictionaries."""
        new_columns = {}
        
        for idx, val in column.items():
            if pd.isna(val) or not isinstance(val, dict):
                continue
                
            # Flatten 1 level deep
            for key, nested_val in val.items():
                new_col_name = f"{col_name}_{key}"
                
                if new_col_name not in new_columns:
                    new_columns[new_col_name] = [None] * len(column)
                
                # If nested value is also a dict/list, convert to JSON string
                if isinstance(nested_val, (dict, list)):
                    new_columns[new_col_name][idx] = json.dumps(nested_val)
                else:
                    new_columns[new_col_name][idx] = nested_val
        
        return new_columns
    
    def _get_database_status(self, success: bool, dataset_name: str) -> str:
        """Generate database status message."""
        if success:
            status = f"✅ Data saved to session database as table '{dataset_name}'"
            log(f"📊✅ {status}", self.verbose)
            return status
        else:
            status = f"❌ Failed to save data to session database"
            log(f"📊❌ {status}", self.verbose)
            return status
    
    def _build_success_response(self, n_rows: int, columns: List[str], dataset_id: str,
                              dataset_name: str, storage_success: bool, hit_max_limit: bool,
                              total_rows: int = None) -> Dict:
        """Build success response."""
        db_status = self._get_database_status(storage_success, dataset_name)
        
        response = {
            "n_rows": n_rows,
            "n_columns": len(columns),
            "columns": columns,
            "dataset_file_name": f"{dataset_id}.json",
            "dataset_name": dataset_name,
            "database_status": db_status,
            "sql_ready": True if self.thread_id else False,
            "usage_hint": f"You can now query this data using SQL. For example: 'SELECT * FROM {dataset_name};'",
            "shape": f"{n_rows} rows × {len(columns)} columns",
            "toolDisplayQuery": f"SELECT * FROM {dataset_name}" if self.thread_id else None,
            "producer_consumer_pattern": True
        }
        
        if total_rows is not None:
            response["total_rows_in_dataset"] = total_rows
            
        if hit_max_limit:
            self._add_limit_warning(response, total_rows)
        
        return response
    
    def _add_limit_warning(self, response: Dict, total_rows: int = None) -> None:
        """Add warning message when hitting row limit."""
        if total_rows:
            missing_rows = total_rows - 75000
            response["warning"] = f"⚠️ Downloaded only 75,000 of {total_rows:,} total rows due to download dataset tool limitation. {missing_rows:,} rows were not downloaded."
            response["missing_rows"] = missing_rows
            log(f"📊⚠️ Tool limitation: Downloaded 75,000 of {total_rows:,} rows. {missing_rows:,} rows missing.", self.verbose)
        else:
            response["warning"] = f"⚠️ Downloaded the maximum limit of 75,000 rows. The full dataset may contain additional rows due to download dataset tool limitation."
        
        response["hit_max_limit"] = True
        response["tool_limitation"] = "The download_dataset tool is limited to 75,000 rows to prevent memory issues on the server."


@tool
def download_dataset(
    dataset_id: str, 
    dataset_name: str, 
    state: Annotated[dict, InjectedState], 
    config: RunnableConfig = None
):
    """
    Download a dataset from the City of San Francisco Open Data Portal using producer-consumer pattern.
    This tool downloads data efficiently using parallel requests with bounded memory usage.
    
    IMPORTANT LIMITATION: This tool can only download up to 75,000 rows due to memory constraints.
    If a dataset has more than 75,000 rows, only the first 75,000 will be downloaded and the tool
    will report the total number of missing rows.

    Args:
        dataset_id: The ID of the dataset to download from SF Open Data Portal.
        dataset_name: The name of the dataset to download from SF Open Data Portal. Will be used as the table name in the session database.

    Returns:
        Summary of the downloaded dataset including:
        - Basic statistics and column information
        - Table name for SQL queries
        - Number of rows and columns
        - Total rows in the original dataset
        - Warning if hitting the 75,000 row limit
        - Number of missing rows if limit was hit
    """
    thread_id = state.get("thread_id", "default")
    verbose = config.get("configurable", {}).get("verbose", True) if config else True
    
    downloader = DatasetDownloader(thread_id, verbose)
    return downloader.download_and_store(dataset_id, dataset_name)