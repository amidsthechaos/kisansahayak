# qdrant_service.py - responsible for Qdrant operations
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct, Filter, FieldCondition, MatchValue
from ..config import settings
import logging

# backend/app/services/qdrant_service.py
from qdrant_client import QdrantClient
from app.config import settings

client = QdrantClient(url=settings.QDRANT_HOST)

def create_collection_if_not_exists(collection_name: str):
    if collection_name not in client.get_collections().collections:
        client.recreate_collection(collection_name=collection_name)


logger = logging.getLogger("kisansahayak.qdrant")

class QdrantService:
    def __init__(self):
        url = settings.QDRANT_HOST
        api_key = settings.QDRANT_API_KEY or None
        self.client = QdrantClient(url=url, api_key=api_key, prefer_grpc=False)
        self.collection = settings.QDRANT_COLLECTION

    def ensure_collection(self, vector_size: int):
        # create collection if not exists
        try:
            if not self.client.get_collection(self.collection, skip_missing=True):
                self.client.recreate_collection(
                    collection_name=self.collection,
                    vectors_config=VectorParams(size=vector_size, distance=Distance.COSINE)
                )
        except Exception:
            # get_collection may throw; attempt safe create
            self.client.create_collection(
                collection_name=self.collection,
                vectors_config=VectorParams(size=vector_size, distance=Distance.COSINE)
            )

    def upsert_points(self, points: list):
        """
        points: list of PointStruct or dicts with id, vector, payload
        payload should include: source_url, retrieved_at, doc_id, chunk_order
        """
        self.client.upsert(collection_name=self.collection, points=points, wait=True)

    def search(self, vector, top_k=6, filter_payload: dict = None):
        """
        filter_payload optional to filter by e.g. {'source': 'ICAR', 'state': 'Uttar Pradesh'}
        """
        q_filter = None
        if filter_payload:
            conditions = []
            for k, v in filter_payload.items():
                conditions.append(FieldCondition(key=k, match=MatchValue(value=v)))
            q_filter = Filter(must=conditions)
        hits = self.client.search(collection_name=self.collection, query_vector=vector, limit=top_k, query_filter=q_filter)
        return hits

qdrant = QdrantService()
