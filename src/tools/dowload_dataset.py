import pandas as pd 
from typing import Annotated, Dict, List, Union
import json

from src.utils.sf_open_data_api import download_dataset_from_api, download_dataset_parallel, get_dataset_row_count
from langchain.tools import tool
from langgraph.prebuilt import InjectedState
from src.utils.logger import log 
from langchain_core.runnables import RunnableConfig
from src.tools.query_database import store_downloaded_data


class DatasetDownloader:
    """Handles downloading and storing datasets from SF Open Data Portal."""
    
    def download_and_store(
        self, 
        dataset_id: str, 
        dataset_name: str, 
        state: dict, 
        config: RunnableConfig = None,
        use_parallel: bool = True
    ) -> Dict:
        # Extract configuration
        self.thread_id = state.get("thread_id", "default")
        self.verbose = config.get("configurable", {}).get("verbose", True) if config else True
        
        # Always get total row count first for accurate reporting
        total_rows = get_dataset_row_count(dataset_id, self.verbose)
        
        # Download and process data
        data_json, hit_max_limit = self._fetch_data(dataset_id, use_parallel, total_rows)
        dataset_df = self._process_data(data_json)
        
        # Store in database
        storage_data = self._prepare_for_storage(dataset_df)
        storage_success = self._store_in_database(storage_data, dataset_name)
        
        # Build response
        db_status = self._handle_database_status(storage_success, dataset_name)
        
        return self._build_response(
            dataset_df, dataset_id, dataset_name, db_status, hit_max_limit, total_rows
        )
    
    def _fetch_data(self, dataset_id: str, use_parallel: bool = True, total_rows: int = None) -> tuple[List[Dict], bool]:
        """Fetch dataset from API."""
        # Use parallel download for larger datasets (>10k rows) if enabled
        if use_parallel and total_rows and total_rows > 10000:
            log(f"📊 Using parallel download for large dataset ({total_rows:,} rows)", self.verbose)
            dataset_id, data_json, hit_max_limit = download_dataset_parallel(dataset_id, self.verbose)
        else:
            dataset_id, data_json, hit_max_limit = download_dataset_from_api(dataset_id, self.verbose)
        
        return data_json, hit_max_limit
    
    def _process_data(self, data_json: List[Dict]) -> pd.DataFrame:
        """Convert JSON data to DataFrame and process it."""
        # Convert to DataFrame
        df = pd.DataFrame(data_json)
        
        # Process DataFrame: flatten JSON columns
        log(f"📊 Flattening JSON columns...", self.verbose)
        df = self._flatten_json_columns(df)
        
        log(f"📊 Dataset: {df.columns}, {df.shape}", self.verbose)
        log(f"📊 Data JSON: {df.to_dict('records')[0:3]}", self.verbose)
        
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
    
    def _prepare_for_storage(self, df: pd.DataFrame) -> List[Dict]:
        """Prepare DataFrame for storage by converting to dict format."""
        # Convert datetime columns to ISO format strings for SQLite compatibility
        for col in df.columns:
            if pd.api.types.is_datetime64_any_dtype(df[col]):
                df[col] = df[col].dt.strftime('%Y-%m-%d %H:%M:%S').where(
                    df[col].notna(), None
                )
        
        return df.to_dict('records')
    
    def _store_in_database(self, data: List[Dict], table_name: str) -> bool:
        """Store data in the session database."""
        if not self.thread_id:
            return False
        return store_downloaded_data(data, table_name, self.thread_id)
    
    def _handle_database_status(self, success: bool, dataset_name: str) -> str:
        """Generate database status message and log it."""
        if not self.thread_id:
            db_status = "⚠️ No thread_id provided - data not saved to session database"
        elif success:
            db_status = f"✅ Data saved to session database as table '{dataset_name}'"
        else:
            db_status = f"❌ Failed to save data to session database"
        
        # Log the status
        if '✅' in db_status:
            log(f"📊✅ {db_status}", self.verbose)
        else:
            log(f"📊❌ {db_status}", self.verbose)
            
        return db_status
    
    def _build_response(
        self, 
        dataset: pd.DataFrame, 
        dataset_id: str, 
        dataset_name: str, 
        db_status: str,
        hit_max_limit: bool,
        total_rows: int = None
    ) -> Dict:
        """Build the final response dictionary."""
        response = {
            "n_rows": len(dataset),
            "n_columns": len(dataset.columns),
            "columns": dataset.columns.tolist(),
            "dataset_file_name": f"{dataset_id}.json",
            "dataset_name": dataset_name,
            "database_status": db_status,
            "sql_ready": True if self.thread_id else False,
            "usage_hint": f"You can now query this data using SQL. For example: 'SELECT * FROM {dataset_name};'",
            "shape": f"{len(dataset)} rows × {len(dataset.columns)} columns",
            "toolDisplayQuery": f"SELECT * FROM {dataset_name}" if self.thread_id else None
        }
        
        # Always include total row count if available
        if total_rows is not None:
            response["total_rows_in_dataset"] = total_rows
            
        # Add warning if we hit the max limit
        if hit_max_limit:
            if total_rows:
                missing_rows = total_rows - 75000
                response["warning"] = f"⚠️ Downloaded only 75,000 of {total_rows:,} total rows due to download dataset tool limitation. {missing_rows:,} rows were not downloaded."
                response["missing_rows"] = missing_rows
                log(f"📊⚠️ Tool limitation: Downloaded 75,000 of {total_rows:,} rows. {missing_rows:,} rows missing.", self.verbose)
            else:
                response["warning"] = f"⚠️ Downloaded the maximum limit of 75,000 rows. The full dataset may contain additional rows due to download dataset tool limitation."
            
            response["hit_max_limit"] = True
            response["tool_limitation"] = "The download_dataset tool is limited to 75,000 rows to prevent memory issues on the server."
        
        return response


@tool
def download_dataset(
    dataset_id: str, 
    dataset_name: str, 
    state: Annotated[dict, InjectedState], 
    config: RunnableConfig = None
):
    """
    Download a dataset from the City of San Francisco Open Data Portal and save to session database.
    This tool downloads data and makes it available for SQL queries in the current session.
    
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
    downloader = DatasetDownloader()
    return downloader.download_and_store(dataset_id, dataset_name, state, config)