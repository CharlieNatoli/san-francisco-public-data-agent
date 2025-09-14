import pandas as pd


from src.utils.sf_open_data_api import download_dataset_from_api
from langchain.tools import tool
from src.utils.summarize_dataset import PandasDFSummarizer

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

    dataset = pd.read_json(dataset_path)

    return {
        "summary": PandasDFSummarizer().summarize_df(dataset),
        "dataset_file_name": dataset_path.name
    }




