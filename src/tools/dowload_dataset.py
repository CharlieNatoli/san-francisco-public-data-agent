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

    download_dataset_from_api(dataset_id)

    storage_manager = StorageManager()

    print(f"🍧 Reading dataset from GCS: {dataset_id}.json")
    data_json = storage_manager.read_json(f"{dataset_id}.json")
    print(f"🍧 Data JSON: {data_json[0:3]}")
    # json_buffer = io.BytesIO(json.dumps(data_json).encode())
    # print(f"🍧 JSON Buffer (just the start of the buffer): {json_buffer.read(100)}")
    json_string = json.dumps(data_json)
    print(f"🍧 JSON String (just the start): {json_string[0:100]}")
    dataset = pd.read_json(json_string)
    print(f"🍧 Dataset: {dataset.columns}, {dataset.shape}")
    return {
        "summary": PandasDFSummarizer().summarize_df(dataset),
        "dataset_file_name": f"{dataset_id}.json"
    }




