
from __future__ import annotations 
import os 
import sys
from typing import Any, Dict, List
from pinecone import Pinecone, ServerlessSpec
from dotenv import load_dotenv 
from src.secrets import secrets_manager

EMBEDDINGS_MODEL = "multilingual-e5-large"   # Pinecone Inference model id
E5_DIM = 1024 
    
load_dotenv() 

def get_pc() -> Pinecone:
    print("Getting Pinecone client")
    api_key = secrets_manager.get_secret("PINECONE_API_KEY") 
    if not api_key:
        sys.exit("PINECONE_API_KEY not set")
    return Pinecone(api_key=api_key)


def list_datasets_from_api_catalog(query: str, index_name= "sf-open-data-api-catalog",   namespace: str = "sf_data_api_project", k: int = 10) -> List[Dict[str, Any]]:
    pc = get_pc()
    print("🌰 Completed getting Pinecone client")
    index = pc.Index(index_name)
    print("🌰 Completed getting Pinecone index")

    q_emb = pc.inference.embed(
        model=EMBEDDINGS_MODEL,
        inputs=[query],
        parameters={
            "input_type": "query",   # important for E5
            "truncate": "END"
        }
    )[0]["values"]
    print("🌰 Completed embedding query")
    res = index.query(vector=q_emb, top_k=k, include_metadata=True, namespace=namespace)
    print("🌰 Completed querying index")
    matches = res.get("matches", [])
    return matches
     