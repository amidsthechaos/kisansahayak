# backend/app/routers/chat.py
from fastapi import APIRouter, Depends, HTTPException
from ..services.qdrant_service import qdrant
from ..services.embeddings_service import embeddings_svc
from ..services.llm_client import llm_client, build_prompt
from ..db import db
from ..config import settings
import json
from typing import List, Dict, Any
from pydantic import BaseModel
import uuid
import datetime
import logging

logger = logging.getLogger("kisansahayak.chat")

router = APIRouter(prefix="/chat", tags=["chat"])

class ChatRequest(BaseModel):
    user_id: str
    chat_id: str = None
    message: str
    language: str = None
    location: Dict[str, float] = None  # {lat, lon}
    soil_ph: float = None

@router.post("/query")
async def query_chat(payload: ChatRequest):
    # 1) Sanity: embed user query
    texts = [payload.message]
    vectors = embeddings_svc.embed_texts(texts)
    q_vector = vectors[0].tolist()
    # 2) Optional filtering: limit retrieval to user's state or crop (example)
    filters = {}
    # (You can add location->state mapping to tune filter.)
    # 3) Retrieve from Qdrant
    hits = qdrant.search(vector=q_vector, top_k=settings.RAG_TOP_K)
    retrieved_docs = []
    for h in hits:
        # h.payload contains the stored metadata; h.id is qdrant id
        payload_meta = h.payload or {}
        retrieved_docs.append({
            "qdrant_id": str(h.id),
            "score": float(h.score) if hasattr(h, 'score') else None,
            "excerpt": payload_meta.get("excerpt"),
            "text": payload_meta.get("text"),
            "source_url": payload_meta.get("source_url"),
            "retrieved_at": payload_meta.get("retrieved_at")
        })

    # 4) If no retrieved docs, follow the "no-hallucination" rule
    if not retrieved_docs:
        return {"answer": "I don't know, would you like me to check official sources?", "sources": []}

    # 5) Build LLM prompt
    user_profile = {}  # load user_profile from DB if needed (omitted for brevity)
    prompt = build_prompt(payload.message, retrieved_docs, user_profile, language=payload.language)
    logger.debug("Prompt length: %d", len(prompt))

    # 6) Generate with LLM
    gen = llm_client.generate(prompt, max_tokens=600, temperature=0.0)

    # 7) Try to extract the JSON block at the end of model output (we instructed that)
    sources = []
    answer_text = gen
    try:
        # Model should include a JSON block in triple-backticks; attempt to parse last json block.
        if "```" in gen:
            json_block = gen.split("```")[-2]  # last code block
            parsed = json.loads(json_block.strip())
            answer_text = parsed.get("answer", answer_text)
            sources = parsed.get("sources", [])
    except Exception as e:
        logger.warning("Failed to parse model JSON: %s", e)

    # 8) Persist chat & message (create chat if necessary)
    if payload.chat_id is None:
        chat_id = str(uuid.uuid4())
        await db.execute("INSERT INTO chats (id, user_id, title) VALUES ($1, $2, $3)", chat_id, payload.user_id, "New Chat")
    else:
        chat_id = payload.chat_id

    message_id = str(uuid.uuid4())
    await db.execute(
        "INSERT INTO chat_messages (id, chat_id, user_id, role, content, sources, created_at) VALUES ($1,$2,$3,$4,$5,$6,$7)",
        message_id, chat_id, payload.user_id, "assistant", answer_text, json.dumps(sources), datetime.datetime.utcnow()
    )

    return {"chat_id": chat_id, "message_id": message_id, "answer": answer_text, "sources": sources}
