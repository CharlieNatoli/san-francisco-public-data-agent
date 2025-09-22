import pandas as pd 
from typing import Annotated

from src.utils.sf_open_data_api import download_dataset_from_api
from langchain.tools import tool
from langgraph.prebuilt import InjectedState
from src.utils.summarize_dataset import PandasDFSummarizer 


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
    
    dataset_id, data_json = download_dataset_from_api(dataset_id)

    dataset = pd.DataFrame(data_json)


    print(f"🍧 Dataset: {dataset.columns}, {dataset.shape}")

    print(f"🍧 Data JSON: {data_json[0:3]}")
    
    # Use dataset_id as table name (replace hyphens with underscores for SQL compatibility) 
    # Save to session database
    db_status = "Failed to save data to session database"
    if thread_id:
        if store_downloaded_data(data_json, dataset_name, thread_id):
            db_status = f"✅ Data saved to session database as table '{dataset_name}'"
        else:
            db_status = f"❌ Failed to save data to session database"
    else:
        db_status = "⚠️ No thread_id provided - data not saved to session database"
    print(db_status)
    
    return { 
        "n_rows": len(dataset),
        "n_columns": len(dataset.columns), 
        "columns": dataset.columns.tolist(),
        "dataset_file_name": f"{dataset_id}.json",
        "dataset_name": dataset_name,
        "database_status": db_status, 
        "sql_ready": True if thread_id else False,
        "usage_hint": f"You can now query this data using SQL. For example: 'SELECT * FROM {dataset_name} LIMIT 10'",
        "shape": f"{len(dataset)} rows × {len(dataset.columns)} columns",
        "toolDisplayQuery": f"SELECT * FROM {dataset_name}" if thread_id else None
    }




