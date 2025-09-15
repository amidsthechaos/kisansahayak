# retrieval.py
import qdrant_client
from sentence_transformers import SentenceTransformer

qdrant = qdrant_client.QdrantClient(host="localhost", port=6333)
embedder = SentenceTransformer("sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2")

def retrieve(query, top_k=3):
    vec = embedder.encode(query).tolist()
    results = qdrant.search(
        collection_name="crop_docs",
        query_vector=vec,
        limit=top_k
    )
    docs = []
    for res in results:
        docs.append({
            "text": res.payload["text"],
            "score": res.score,
            "source": res.payload["source"]
        })
    return docs

if __name__ == "__main__":
    q = "Best pesticide for wheat rust"
    docs = retrieve(q)
    for d in docs:
        print(f"{d['source']} ({d['score']:.2f}): {d['text'][:100]}...")
