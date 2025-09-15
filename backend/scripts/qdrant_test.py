# backend/scripts/qdrant_test.py
from app.services.qdrant_service import qdrant
from app.services.embeddings_service import embeddings_svc
from app.config import settings

if __name__ == "__main__":
    qdrant.ensure_collection(vector_size=384)  # example
    texts = ["Wheat thrives in pH between 6 and 7.5", "Rice prefers waterlogged soils."]
    vectors = embeddings_svc.embed_texts(texts)
    from qdrant_client.models import PointStruct
    points = []
    for i, (t, v) in enumerate(zip(texts, vectors)):
        points.append(PointStruct(id=f"test-{i}", vector=v.tolist(), payload={"source_url":"test://local","retrieved_at":"2025-09-15T00:00:00Z","text":t,"excerpt":t[:200],"source":"unit-test"}))
    qdrant.upsert_points(points)
    print("Upserted test points")
