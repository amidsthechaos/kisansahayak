# backend/app/config.py
# Centralized config loaded from environment variables

from pydantic import BaseSettings


class Settings(BaseSettings):
    # Supabase/Postgres
    DATABASE_URL: str  # e.g. from Supabase: postgres://...
    SUPABASE_URL: str = None
    SUPABASE_KEY: str = None

    # Qdrant
    QDRANT_HOST: str = "http://qdrant:6333"
    QDRANT_API_KEY: str = None
    QDRANT_COLLECTION: str = "kisansahayak_docs"

    # Embeddings
    EMBEDDING_MODEL: str = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"

    # LLM backend options: "hf" or "llama"
    LLM_PROVIDER: str = "hf"
    HF_MODEL_NAME: str = "meta-llama/Llama-2-7b-chat-hf"  # example; choose local/offline models in prod
    LLAMA_CPP_MODEL_PATH: str = "/models/llama.bin"

    # Whisper/Vosk/Coqui endpoints or local binary paths
    WHISPER_CPP_PATH: str = "/usr/local/bin/whisper.cpp"  # optional
    VOSK_MODEL_PATH: str = "/models/vosk"

    # App behavior
    RAG_TOP_K: int = 6
    MAX_CHUNK_TOKENS: int = 512
    DEFAULT_LANGUAGE: str = "hi-IN"

    # Security
    SECRET_KEY: str = "changeme"
    ALLOWED_ORIGINS: str = "*"

    class Config:
        env_file = ".env"


settings = Settings()
