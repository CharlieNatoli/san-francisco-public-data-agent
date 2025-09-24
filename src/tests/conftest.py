"""
Shared fixtures and mocks for testing AI agent tools.
"""
import pytest
from unittest.mock import Mock, MagicMock
import json


# Sample dataset metadata that matches SF Open Data structure
SAMPLE_DATASETS = [
    {
        "score": 0.95,
        "id": "abc123",
        "metadata": {
            "id": "abc123",
            "title": "Housing Production by Year",
            "description": "Annual housing production data for San Francisco",
            "descripction": "Annual housing production data for San Francisco",  # Typo matches real data
            "theme": ["Housing", "Development"],
            "landingPage": "https://data.sfgov.org/Housing-and-Buildings/Housing-Production-by-Year/abc123"
        }
    },
    {
        "score": 0.87,
        "id": "def456", 
        "metadata": {
            "id": "def456",
            "title": "Police Incidents",
            "description": "Police incident reports from SFPD",
            "theme": ["Public Safety"],
            "landingPage": "https://data.sfgov.org/Public-Safety/Police-Incidents/def456"
        }
    },
    {
        "score": 0.72,
        "id": "ghi789",
        "metadata": {
            "id": "ghi789", 
            "title": "Restaurant Inspections",
            "description": "Health department restaurant inspection scores",
            "theme": ["Health", "Business"],
            "landingPage": "https://data.sfgov.org/Health-and-Social-Services/Restaurant-Inspections/ghi789"
        }
    }
]


# Sample dataset JSON data for downloads
SAMPLE_DATASET_JSON = [
    {
        "year": "2022",
        "units_produced": 3245,
        "affordable_units": 1200,
        "market_rate_units": 2045,
        "date_completed": "2022-12-31T00:00:00.000"
    },
    {
        "year": "2021", 
        "units_produced": 2890,
        "affordable_units": 980,
        "market_rate_units": 1910,
        "date_completed": "2021-12-31T00:00:00.000"
    },
    {
        "year": "2020",
        "units_produced": 2134,
        "affordable_units": 756,
        "market_rate_units": 1378, 
        "date_completed": "2020-12-31T00:00:00.000"
    }
]


@pytest.fixture
def mock_pinecone():
    """Mock Pinecone client and related components."""
    mock_pc = Mock()
    mock_index = Mock()
    mock_inference = Mock()
    
    # Mock inference.embed to return fake embeddings
    mock_inference.embed.return_value = [{"values": [0.1] * 1024}]
    
    # Mock index.query to return sample datasets
    mock_index.query.return_value = {
        "matches": SAMPLE_DATASETS,
        "namespace": "sf_data_api_project"
    }
    
    # Wire up the mocks
    mock_pc.Index.return_value = mock_index
    mock_pc.inference = mock_inference
    
    return mock_pc, mock_index, mock_inference


@pytest.fixture  
def mock_requests():
    """Mock requests.get and response objects."""
    mock_response = Mock()
    mock_response.json.return_value = SAMPLE_DATASET_JSON
    mock_response.raise_for_status.return_value = None
    mock_response.status_code = 200
    
    mock_get = Mock(return_value=mock_response)
    
    return mock_get, mock_response


@pytest.fixture
def mock_openai_model():
    """Mock OpenAI model for search_datasets re-ranking."""
    mock_model = Mock()
    
    # Mock successful re-ranking response
    mock_response = Mock()
    mock_response.content = json.dumps({
        "datasets": [
            {
                "id": "abc123",
                "title": "Housing Production by Year", 
                "landingPage": "https://data.sfgov.org/Housing-and-Buildings/Housing-Production-by-Year/abc123"
            }
        ]
    })
    
    mock_model.invoke.return_value = mock_response
    return mock_model


@pytest.fixture
def sample_state():
    """Sample state object for tools that require injected state."""
    return {
        "thread_id": "test_thread_123",
        "user_id": "test_user"
    }


@pytest.fixture 
def sample_config():
    """Sample config object for tools."""
    return {
        "configurable": {
            "verbose": False
        }
    }


# Helper functions for test data
def create_empty_pinecone_response():
    """Create empty Pinecone response for testing edge cases."""
    return {"matches": [], "namespace": "sf_data_api_project"}


def create_malformed_dataset():
    """Create malformed dataset for testing error handling."""
    return {
        "score": 0.5,
        "id": "bad123",
        "metadata": {
            # Missing required fields like title, landingPage
            "description": "Incomplete dataset"
        }
    }


def create_requests_error():
    """Create mock requests response that raises an error."""
    mock_response = Mock()
    mock_response.raise_for_status.side_effect = Exception("HTTP 404 Not Found")
    return mock_response