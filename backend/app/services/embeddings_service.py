# embeddings_service.py
from sentence_transformers import SentenceTransformer
from ..config import settings
import logging

logger = logging.getLogger("kisansahayak.embeddings")

class EmbeddingsService:
    def __init__(self, model_name: str = None):
        model_name = model_name or settings.EMBEDDING_MODEL
        logger.info("Loading embedding model: %s", model_name)
        self.model = SentenceTransformer(model_name)

    def embed_texts(self, texts: list):
        # Returns list of vectors
        return self.model.encode(texts, show_progress_bar=False, convert_to_numpy=True)

embeddings_svc = EmbeddingsService()
