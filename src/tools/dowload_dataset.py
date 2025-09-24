import pandas as pd 
from typing import Annotated
import json

from src.utils.sf_open_data_api import download_dataset_from_api
from langchain.tools import tool
from langgraph.prebuilt import InjectedState
from src.utils.summarize_dataset import PandasDFSummarizer
from src.utils.logger import log 

## TODO - is this needed?
def detect_and_parse_dates(df: pd.DataFrame, verbose: bool = True) -> pd.DataFrame:
    """
    Detect columns that contain date strings and convert them to datetime objects.
    This ensures proper storage in SQLite and enables date-based SQL operations.
    
    Args:
        df: Input DataFrame with potential date columns as strings
        
    Returns:
        DataFrame with date columns converted to datetime type
    """
    df_copy = df.copy()
    
    # Common date patterns to check
    date_patterns = [
        r'\d{4}-\d{2}-\d{2}',  # YYYY-MM-DD
        r'\d{2}/\d{2}/\d{4}',  # MM/DD/YYYY
        r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}',  # ISO format with time
    ]
    
    for col in df_copy.columns:
        # Skip if column is already datetime
        if pd.api.types.is_datetime64_any_dtype(df_copy[col]):
            continue
            
        # Skip if column has no data
        if df_copy[col].isna().all():
            continue
            
        # Get a sample of non-null values
        sample = df_copy[col].dropna().head(10).astype(str)
        
        # Check if sample values match date patterns
        is_date_like = False
        for pattern in date_patterns:
            if sample.str.match(pattern).any():
                is_date_like = True
                break
        
        # Try to parse as datetime if it looks like dates
        if is_date_like:
            try:
                # Use pandas to_datetime with infer_datetime_format for flexibility
                # This handles ISO format like "2004-05-05T00:00:00.000" well
                df_copy[col] = pd.to_datetime(df_copy[col], infer_datetime_format=True, errors='coerce')
                
                # Check if parsing was successful (at least 50% non-null)
                if df_copy[col].notna().sum() / len(df_copy) > 0.5:
                    # Date parsing successful - silent
                    log(f"  📅 Parsed date column: {col}", verbose)
                else:
                    # Revert if parsing failed for too many values
                    df_copy[col] = df[col]
                    
            except Exception as e:
                # If parsing fails, keep original
                # Could not parse as date - silent
                df_copy[col] = df[col]
    
    return df_copy


def flatten_json_columns(df: pd.DataFrame) -> pd.DataFrame:
    """
    Flatten JSON/dict columns in a DataFrame. Goes 1 level deep - deeper nesting gets json.dumps.
    
    Args:
        df: Input DataFrame with potential dict/JSON columns
        
    Returns:
        DataFrame with dict columns flattened or converted to JSON strings
    """
    df_copy = df.copy()
    
    for col in df_copy.columns:
        # Check if column contains dict objects
        sample_values = df_copy[col].dropna().head(10)
        if len(sample_values) == 0:
            continue
            
        # Check if any values are dictionaries
        has_dicts = any(isinstance(val, dict) for val in sample_values)
        
        if has_dicts:
            # Flattening JSON column - silent
            new_columns = {}
            
            # Process each row
            for idx, val in df_copy[col].items():
                if pd.isna(val) or not isinstance(val, dict):
                    continue
                    
                # Flatten 1 level deep
                for key, nested_val in val.items():
                    new_col_name = f"{col}_{key}"
                    
                    if new_col_name not in new_columns:
                        new_columns[new_col_name] = [None] * len(df_copy)
                    
                    # If nested value is also a dict/list, convert to JSON string
                    if isinstance(nested_val, (dict, list)):
                        new_columns[new_col_name][idx] = json.dumps(nested_val)
                    else:
                        new_columns[new_col_name][idx] = nested_val
            
            # Add new columns to DataFrame
            for new_col_name, values in new_columns.items():
                df_copy[new_col_name] = values
            
            # Drop the original column
            df_copy = df_copy.drop(columns=[col])
    
    return df_copy


@tool
def download_dataset(dataset_id: str, dataset_name: str, state: Annotated[dict, InjectedState]):
    """
    Download a dataset from the City of San Francisco Open Data Portal and save to session database.
    This tool downloads data and makes it available for SQL queries in the current session.

    Args:
        dataset_id: The ID of the dataset to download from SF Open Data Portal.
        dataset_name: The name of the dataset to download from SF Open Data Portal. Will be used as the table name in the session database.

    Returns:
        Summary of the downloaded dataset including:
        - Basic statistics and column information
        - Table name for SQL queries
        - Number of rows and columns
        - Sample data
    """
    from src.tools.query_database import store_downloaded_data
    
    # Get thread_id from the injected state
    thread_id = state.get("thread_id", "default")
    
    verbose = config.get("configurable", {}).get("verbose", True) if config else True
    dataset_id, data_json = download_dataset_from_api(dataset_id, verbose)

    dataset = pd.DataFrame(data_json)
    
    # Parse date columns for better SQLite compatibility
    log(f"📊 Detecting and parsing date columns...", verbose)
    dataset = detect_and_parse_dates(dataset, verbose)
    
    # Flatten JSON columns for SQLite compatibility  
    log(f"📊 Flattening JSON columns...", verbose)
    dataset = flatten_json_columns(dataset)

    log(f"📊 Dataset: {dataset.columns}, {dataset.shape}", verbose)

    log(f"📊 Data JSON: {data_json[0:3]}", verbose)
    
    # Convert DataFrame back to dict for storage (with parsed dates)
    # Convert datetime columns to ISO format strings for SQLite compatibility
    for col in dataset.columns:
        if pd.api.types.is_datetime64_any_dtype(dataset[col]):
            dataset[col] = dataset[col].dt.strftime('%Y-%m-%d %H:%M:%S').where(dataset[col].notna(), None)
    
    parsed_data_json = dataset.to_dict('records')
    
    # Use dataset_id as table name (replace hyphens with underscores for SQL compatibility) 
    # Save to session database
    db_status = "Failed to save data to session database"
    if thread_id:
        if store_downloaded_data(parsed_data_json, dataset_name, thread_id):
            db_status = f"✅ Data saved to session database as table '{dataset_name}'"
        else:
            db_status = f"❌ Failed to save data to session database"
    else:
        db_status = "⚠️ No thread_id provided - data not saved to session database"
    
    if 'successfully' in db_status.lower() or '✅' in db_status:
        log(f"📊✅ {db_status}", verbose)
    else:
        log(f"📊❌ {db_status}", verbose)
    
    return { 
        "n_rows": len(dataset),
        "n_columns": len(dataset.columns), 
        "columns": dataset.columns.tolist(),
        "dataset_file_name": f"{dataset_id}.json",
        "dataset_name": dataset_name,
        "database_status": db_status, 
        "sql_ready": True if thread_id else False,
        "usage_hint": f"You can now query this data using SQL. For example: 'SELECT * FROM {dataset_name};'",
        "shape": f"{len(dataset)} rows × {len(dataset.columns)} columns",
        "toolDisplayQuery": f"SELECT * FROM {dataset_name}" if thread_id else None
    }




