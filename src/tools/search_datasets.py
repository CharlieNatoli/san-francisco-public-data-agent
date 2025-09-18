from langchain.tools import tool
from langchain.chat_models import init_chat_model
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage
import json
from typing import Any, Dict, List

from src.utils.sf_datasets_list import list_datasets_from_api_catalog
from src.secrets import secrets_manager

@tool
def search_datasets(topic: str) -> str:

    """
    Search for datasets from the City of San Francisco Open Data Portal.
    
    Args:
        topic: Topic to look for. Tool will search for datasets that are relevant to the topic. 1-2 sentences.
        
    Returns:
        A string response from GPT-4o containing 1-3 datasets (prefer 1) with only id, landingPage, and title. The string may include markdown fences like ```json, which is acceptable.
    """ 

    datasets_list = list_datasets_from_api_catalog(topic)

    # Prepare compact candidate objects for the ranker
    candidates: List[Dict[str, Any]] = []
    for item in datasets_list:
        meta: Dict[str, Any] = item.get("metadata", {}) or {}
        candidates.append(
            {
                "id": item.get("id"),
                "title": meta.get("title"),
                # Note: the source may misspell description as "descripction"; fall back to either
                "description": meta.get("descripction") or meta.get("description"),
                "theme": meta.get("theme"),
                "landingPage": meta.get("landingPage"),
                "score": item.get("score"),
            }
        )

    # Call GPT-4o to exercise editorial judgment and return the 1-3 most relevant
    model = init_chat_model(
        "openai:gpt-4o",
        api_key=secrets_manager.get_secret("OPENAI_API_KEY")
        )
    instruction = (
        "You are re-ranking SF Open Data datasets for a user query. "
        "Carefully read the query and the 10 candidate datasets. "
        "Return ONLY the 1 to 3 most relevant datasets. Prefer a single dataset if only one truly fits. "
        "Exercise strong editorial judgment: if a dataset seems only tangential, do not include it. "
        "Output JSON with the shape {\"datasets\": [{\"id\": string, \"landingPage\": string, \"title\": string}, ...]} with 1-3 items. "
        "No explanations."
    )

    prompt = (
        f"User query:\n{topic}\n\n"
        f"Candidates (JSON):\n{json.dumps(candidates, ensure_ascii=False)}\n\n"
        "Respond with JSON only."
    )

    try:
        response = model.invoke(
            [
                SystemMessage(content=instruction),
                HumanMessage(content=prompt),
                AIMessage(content="{")
            ]
        )
        content = getattr(response, "content", "") if response is not None else ""
        if isinstance(content, str) and content.strip():
            return content
    except Exception:
        pass

    # Fallback: choose top 1-3 by original score and return as JSON string
    top_sorted = sorted(datasets_list, key=lambda x: x.get("score", 0), reverse=True)[:3]
    fallback = []
    for item in top_sorted:
        meta = item.get("metadata", {}) or {}
        fallback.append(
            {
                "id": item.get("id"),
                "landingPage": meta.get("landingPage"),
                "title": meta.get("title"),
            }
        )
    return json.dumps({"datasets": fallback}, ensure_ascii=False)


 