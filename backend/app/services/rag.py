# rag.py - orchestrates retrieval + generation + post-processing
from .qdrant_service import qdrant
from .embeddings_service import embeddings_svc
from .llm_client import build_prompt, llm_client
from ..config import settings
import logging
import datetime
import json
from ..db import db

logger = logging.getLogger("kisansahayak.rag")

async def retrieve_docs_for_query(query: str, top_k: int = None):
    vec = embeddings_svc.embed_texts([query])[0].tolist()
    _top_k = top_k or settings.RAG_TOP_K
    hits = qdrant.search(vector=vec, top_k=_top_k)
    docs = []
    for h in hits:
        payload = h.payload or {}
        docs.append({
            "qdrant_id": str(h.id),
            "score": getattr(h, "score", None),
            "excerpt": payload.get("excerpt"),
            "text": payload.get("text"),
            "source_url": payload.get("source_url"),
            "retrieved_at": payload.get("retrieved_at")
        })
    return docs

def pesticide_disclaimer_needed(answer_text: str) -> bool:
    kws = ["pesticide", "insecticide", "herbicide", "fungicide", "chemical"]
    return any(k in answer_text.lower() for k in kws)

async def generate_answer(query: str, user_profile=None, language: str = None):
    docs = await retrieve_docs_for_query(query)
    if not docs:
        return {"answer": "I don't know, would you like me to check official sources?", "sources": []}
    prompt = build_prompt(query, docs, user_profile=user_profile, language=language)
    raw = llm_client.generate(prompt, max_tokens=600, temperature=0.0)
    # parse JSON block as earlier
    answer = raw
    sources = []
    try:
        if "```" in raw:
            j = raw.split("```")[-2]
            parsed = json.loads(j.strip())
            answer = parsed.get("answer", answer)
            sources = parsed.get("sources", [])
    except Exception as e:
        logger.exception("Failed to parse JSON from model: %s", e)
    # Append pesticide disclaimer if relevant
    if pesticide_disclaimer_needed(answer):
        answer = f"{answer}\n\nUse only as per label instructions and local regulations."
    # Persist chat message is left to API layer
    return {"answer": answer, "sources": sources, "raw": raw}

