from langchain.tools import tool

from src.utils.sf_open_data import list_datasets_from_api_catalog

@tool
def list_datasets(topic: str) -> dict:

    """
    List the datasets from the City of San Francisco Open Data Portal.
    
    Args:
        topic: Topic to look for. Tool will search for datasets that are relevant to the topic. 1-2 sentences.
        
    Returns:
        A list of up to 10 datasets with the highest relevance score for the question.
    """ 

    return list_datasets_from_api_catalog(topic)


 