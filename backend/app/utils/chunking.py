# chunking.py - simple sentence-based chunking for RAG
import nltk
import math

# Ensure nltk punkt is downloaded in your worker startup, or include
# nltk.download("punkt")

def chunk_text(text: str, max_tokens: int = 512):
    """
    Simple chunker based on sentences. Not token-precise but practical.
    For production, integrate tiktoken or model tokenizer.
    """
    from nltk.tokenize import sent_tokenize
    sents = sent_tokenize(text)
    chunks = []
    cur = []
    cur_len = 0
    for s in sents:
        # approximate tokens by words
        s_len = max(1, len(s.split()))
        if cur_len + s_len > max_tokens and cur:
            chunks.append(" ".join(cur))
            cur = [s]
            cur_len = s_len
        else:
            cur.append(s)
            cur_len += s_len
    if cur:
        chunks.append(" ".join(cur))
    return chunks
