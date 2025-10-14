from langchain.tools import tool
from langchain.chat_models import init_chat_model
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage
import json
from typing import Any, Dict, List

from src.utils.sf_datasets_list import list_datasets_from_api_catalog
from src.secrets import secrets_manager
from src.prompts import RANKING_PROMPT

 

class DatasetSearcher:
    def __init__(self):
        self.model = init_chat_model(
            "openai:gpt-4o",
            api_key=secrets_manager.get_secret("OPENAI_API_KEY")
        ) 

    def search(self, topic: str, details: str) -> str:
        datasets_list = self._get_datasets_list(topic)
        candidates = self._build_candidates(datasets_list)
        
        model_result = self._rank_with_model(topic, details, candidates)
        if model_result:
            return model_result
            
        return self._fallback_ranking(datasets_list)

    def _get_datasets_list(self, topic: str) -> List[Dict[str, Any]]:
        return list_datasets_from_api_catalog(topic)

    def _build_candidates(self, datasets_list: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        candidates = []
        for item in datasets_list:
            meta: Dict[str, Any] = item.get("metadata", {}) or {}
            candidates.append({
                "id": item.get("id"),
                "title": meta.get("title"),
                "description": meta.get("descripction") or meta.get("description"),
                "theme": meta.get("theme"),
                "landingPage": meta.get("landingPage"),
                "score": item.get("score"),
            })
        return candidates

    def _rank_with_model(self, topic: str, details: str, candidates: List[Dict[str, Any]]) -> str:
        prompt = (
            f"User query:\n{topic}\n\n"
            f"User details:\n{details}\n\n"
            f"Candidates (JSON):\n{json.dumps(candidates, ensure_ascii=False)}\n\n"
            "Respond with JSON only."
        )

        try:
            response = self.model.invoke([
                SystemMessage(content=RANKING_PROMPT),
                HumanMessage(content=prompt),
                AIMessage(content="{")
            ])
            content = getattr(response, "content", "") if response is not None else ""
            if isinstance(content, str) and content.strip():
                return content
        except Exception:
            pass
        return ""

    def _fallback_ranking(self, datasets_list: List[Dict[str, Any]]) -> str:
        top_sorted = sorted(datasets_list, key=lambda x: x.get("score", 0), reverse=True)[:3]
        fallback = []
        for item in top_sorted:
            meta = item.get("metadata", {}) or {}
            fallback.append({
                "id": item.get("id"),
                "landingPage": meta.get("landingPage"),
                "title": meta.get("title"),
            })
        return json.dumps({"datasets": fallback}, ensure_ascii=False)


@tool
def search_datasets(topic: str, details: str) -> str:
    """
    Search for datasets from the City of San Francisco Open Data Portal.
    
    Args:
        topic: Topic to look for. String used for searc query. 
        details: additional details about what its being used for, if there are specific columns or data that you need, or any other acceptance criteria.
            1-2 sentences.
        
    Returns:
        A string response from GPT-4o containing 1-5 datasets with only id, landingPage, and title.  
    """ 
    searcher = DatasetSearcher()
    return searcher.search(topic, details)


 