
# backend/app/main.py
from fastapi import FastAPI
from app.routers import chat, ingestion, voice
from app.logging_config import setup_logging

setup_logging()

app = FastAPI(title="KisanSahayak API", version="1.0")

# Include routers
app.include_router(chat.router, prefix="/chat", tags=["chat"])
app.include_router(ingestion.router, prefix="/ingest", tags=["ingest"])
app.include_router(voice.router, prefix="/voice", tags=["voice"])

@app.get("/")
async def root():
    return {"message": "Welcome to KisanSahayak API"}
