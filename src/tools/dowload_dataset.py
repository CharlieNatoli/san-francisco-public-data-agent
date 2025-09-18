import pandas as pd
import io
import json


from src.utils.sf_open_data_api import download_dataset_from_api
from langchain.tools import tool
from src.utils.summarize_dataset import PandasDFSummarizer
from src.storage_manager import StorageManager


@tool
def download_dataset(dataset_id: str):
    """
    Download a dataset from the City of San Francisco Open Data Portal. 

    Args:
        dataset_id: The ID of the dataset to download.

    Returns:
        The ID of the downloaded dataset.
    """

    dataset_path = download_dataset_from_api(dataset_id)

    storage_manager = StorageManager()

    data_json = storage_manager.read_json(f"{dataset_id}.json")
    json_buffer = io.BytesIO(json.dumps(data_json).encode())

    dataset = pd.read_json(json_buffer)

    return {
        "summary": PandasDFSummarizer().summarize_df(dataset),
        "dataset_file_name": dataset_path.name
    }




