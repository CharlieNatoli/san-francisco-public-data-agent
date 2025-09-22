import pandas as pd
import io
import json
from typing import Annotated

from src.utils.sf_open_data_api import download_dataset_from_api
from langchain.tools import tool
from langgraph.prebuilt import InjectedState
from src.utils.summarize_dataset import PandasDFSummarizer
from src.storage_manager import StorageManager


@tool
def download_dataset(dataset_id: str, state: Annotated[dict, InjectedState]):
    """
    Download a dataset from the City of San Francisco Open Data Portal and save to session database.
    This tool downloads data and makes it available for SQL queries in the current session.

    Args:
        dataset_id: The ID of the dataset to download from SF Open Data Portal.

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
    
    download_dataset_from_api(dataset_id)

    storage_manager = StorageManager()

    print(f"🍧 Reading dataset from GCS: {dataset_id}.json")
    data_json = storage_manager.read_json(f"{dataset_id}.json")
    print(f"🍧 Data JSON: {data_json[0:3]}")
    json_string = json.dumps(data_json)
    print(f"🍧 JSON String (just the start): {json_string[0:100]}")
    dataset = pd.read_json(json_string)
    print(f"🍧 Dataset: {dataset.columns}, {dataset.shape}")
    
    # Use dataset_id as table name (replace hyphens with underscores for SQL compatibility)
    table_name = dataset_id.replace("-", "_")
    
    # Save to session database
    db_status = "Failed to save data to session database"
    if thread_id:
        if store_downloaded_data(data_json, table_name, thread_id):
            db_status = f"✅ Data saved to session database as table '{table_name}'"
        else:
            db_status = f"❌ Failed to save data to session database"
    else:
        db_status = "⚠️ No thread_id provided - data not saved to session database"
    
    # Get column information for the summary
    columns_info = []
    for col in dataset.columns:
        dtype = str(dataset[col].dtype)
        null_count = dataset[col].isnull().sum()
        columns_info.append(f"  - {col} ({dtype}, {null_count} nulls)")
    
    return {
        "summary": PandasDFSummarizer().summarize_df(dataset),
        "dataset_file_name": f"{dataset_id}.json",
        "database_status": db_status,
        "table_name": table_name,
        "sql_ready": True if thread_id else False,
        "usage_hint": f"You can now query this data using SQL. For example: 'SELECT * FROM {table_name} LIMIT 10'",
        "columns": "\n".join(columns_info),
        "shape": f"{len(dataset)} rows × {len(dataset.columns)} columns"
    }




