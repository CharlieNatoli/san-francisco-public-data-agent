 
from src.utils.sf_open_data_api import download_dataset_from_api
from langchain.tools import tool

@tool
def download_dataset(dataset_id: str):
    """
    Download a dataset from the City of San Francisco Open Data Portal. 

    Args:
        dataset_id: The ID of the dataset to download.

    Returns:
        The ID of the downloaded dataset.
    """

    return download_dataset_from_api(dataset_id)
