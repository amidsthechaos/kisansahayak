# ingest_docs.py
import fitz  # PyMuPDF
import hashlib
from sentence_transformers import SentenceTransformer
import qdrant_client

# Load embedding model
embedder = SentenceTransformer("sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2")

# Qdrant client
qdrant = qdrant_client.QdrantClient(host="localhost", port=6333)

def pdf_to_chunks(path, chunk_size=500):
    doc = fitz.open(path)
    text = ""
    for page in doc:
        text += page.get_text()
    words = text.split()
    chunks = [" ".join(words[i:i+chunk_size]) for i in range(0, len(words), chunk_size)]
    return chunks

def store_chunks(chunks, source):
    vectors = []
    for chunk in chunks:
        vec = embedder.encode(chunk).tolist()
        uid = hashlib.md5(chunk.encode()).hexdigest()
        vectors.append({
            "id": uid,
            "vector": vec,
            "payload": {
                "text": chunk,
                "source": source
            }
        })
    qdrant.upsert(collection_name="crop_docs", points=vectors)

if __name__ == "__main__":
    chunks = pdf_to_chunks("ICAR_agriculture_advisory.pdf")
    store_chunks(chunks, source="ICAR Advisory")
    print("PDF ingested into Qdrant ✅")
