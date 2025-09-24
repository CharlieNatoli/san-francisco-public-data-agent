"""
Tests for search_datasets tool.
"""
import pytest
import json
from unittest.mock import patch, Mock

from src.tools.search_datasets import search_datasets
from src.tests.conftest import SAMPLE_DATASETS, create_empty_pinecone_response, create_malformed_dataset


class TestSearchDatasets:
    """Test cases for search_datasets tool."""

    @patch('src.tools.search_datasets.init_chat_model')
    @patch('src.tools.search_datasets.list_datasets_from_api_catalog') 
    def test_successful_search_with_openai_reranking(self, mock_list_datasets, mock_init_model):
        """Test successful search with OpenAI re-ranking."""
        # Setup mocks
        mock_list_datasets.return_value = SAMPLE_DATASETS
        
        mock_model = Mock()
        mock_response = Mock()
        mock_response.content = json.dumps({
            "datasets": [{
                "id": "abc123",
                "title": "Housing Production by Year",
                "landingPage": "https://data.sfgov.org/Housing-and-Buildings/Housing-Production-by-Year/abc123"
            }]
        })
        mock_model.invoke.return_value = mock_response
        mock_init_model.return_value = mock_model
        
        # Execute
        result = search_datasets.invoke({"topic": "housing production"})
        
        # Verify
        assert isinstance(result, str)
        result_json = json.loads(result)
        assert "datasets" in result_json
        assert len(result_json["datasets"]) == 1
        assert result_json["datasets"][0]["id"] == "abc123"
        
        # Verify API calls
        mock_list_datasets.assert_called_once_with("housing production")
        mock_model.invoke.assert_called_once()

    @patch('src.tools.search_datasets.init_chat_model')
    @patch('src.tools.search_datasets.list_datasets_from_api_catalog')
    def test_openai_failure_falls_back_to_pinecone_ranking(self, mock_list_datasets, mock_init_model):
        """Test fallback to Pinecone ranking when OpenAI fails."""
        # Setup mocks
        mock_list_datasets.return_value = SAMPLE_DATASETS
        
        mock_model = Mock()
        mock_model.invoke.side_effect = Exception("OpenAI API error")
        mock_init_model.return_value = mock_model
        
        # Execute
        result = search_datasets.invoke({"topic": "police incidents"})
        
        # Verify - should fall back to top 3 by Pinecone score
        assert isinstance(result, str)
        result_json = json.loads(result)
        assert "datasets" in result_json
        assert len(result_json["datasets"]) == 3  # Top 3 from fallback
        
        # Should be ordered by score (highest first)
        datasets = result_json["datasets"] 
        assert datasets[0]["id"] == "abc123"  # score 0.95
        assert datasets[1]["id"] == "def456"  # score 0.87
        assert datasets[2]["id"] == "ghi789"  # score 0.72

    @patch('src.tools.search_datasets.init_chat_model')
    @patch('src.tools.search_datasets.list_datasets_from_api_catalog')
    def test_empty_search_results(self, mock_list_datasets, mock_init_model):
        """Test handling of empty search results."""
        # Setup mocks
        mock_list_datasets.return_value = []
        
        mock_model = Mock()
        mock_response = Mock()
        mock_response.content = '{"datasets": []}'  # OpenAI returns empty array
        mock_model.invoke.return_value = mock_response
        mock_init_model.return_value = mock_model
        
        # Execute
        result = search_datasets.invoke({"topic": "nonexistent topic"})
        
        # Verify - should return empty datasets array
        assert isinstance(result, str)
        result_json = json.loads(result)
        assert "datasets" in result_json
        assert len(result_json["datasets"]) == 0
        
        # OpenAI IS called even for empty results - that's current behavior
        mock_model.invoke.assert_called_once()

    @patch('src.tools.search_datasets.init_chat_model')
    @patch('src.tools.search_datasets.list_datasets_from_api_catalog')
    def test_malformed_openai_response_returns_malformed_content(self, mock_list_datasets, mock_init_model):
        """Test that malformed OpenAI response is returned as-is (current behavior)."""
        # Setup mocks
        mock_list_datasets.return_value = SAMPLE_DATASETS
        
        mock_model = Mock()
        mock_response = Mock()
        mock_response.content = "invalid json response"  # Malformed
        mock_model.invoke.return_value = mock_response
        mock_init_model.return_value = mock_model
        
        # Execute
        result = search_datasets.invoke({"topic": "housing"})
        
        # Verify - current implementation returns malformed content as-is
        assert isinstance(result, str)
        assert result == "invalid json response"  # Malformed content returned directly

    @patch('src.tools.search_datasets.list_datasets_from_api_catalog')
    def test_pinecone_api_failure(self, mock_list_datasets):
        """Test handling of Pinecone API failures."""
        # Setup mock to raise exception
        mock_list_datasets.side_effect = Exception("Pinecone connection error")
        
        # Execute and verify exception is raised
        with pytest.raises(Exception, match="Pinecone connection error"):
            search_datasets.invoke({"topic": "any topic"})

    @patch('src.tools.search_datasets.init_chat_model')
    @patch('src.tools.search_datasets.list_datasets_from_api_catalog')
    def test_handles_datasets_with_missing_metadata(self, mock_list_datasets, mock_init_model):
        """Test handling of datasets with incomplete metadata."""
        # Setup mocks with malformed dataset
        malformed_datasets = [create_malformed_dataset()]
        mock_list_datasets.return_value = malformed_datasets
        
        mock_model = Mock()
        mock_model.invoke.side_effect = Exception("OpenAI error")  # Force fallback
        mock_init_model.return_value = mock_model
        
        # Execute
        result = search_datasets.invoke({"topic": "test"})
        
        # Verify - should handle missing fields gracefully
        assert isinstance(result, str)
        result_json = json.loads(result)
        assert "datasets" in result_json
        assert len(result_json["datasets"]) == 1
        
        # Check that None/missing fields are handled
        dataset = result_json["datasets"][0]
        assert dataset["id"] == "bad123"
        assert dataset["landingPage"] is None  # Missing in metadata
        assert dataset["title"] is None  # Missing in metadata