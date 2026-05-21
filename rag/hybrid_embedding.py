import voyageai
import numpy as np
import faiss
from rank_bm25 import BM25Okapi
import pickle
from pathlib import Path

VOYAGE_API_KEY = "pa-a7hvwrO-bTC8TB42Ls3k3KeNnpg6SVWgKZoGPiWkFvI"

vo = voyageai.Client(api_key=VOYAGE_API_KEY)

CHUNK_SIZE = 400
CHUNK_OVERLAP = 50


def chunk_text(text, chunk_size=400, overlap=50):
    chunks = []
    start = 0
    length = len(text)

    while start < length:
        end = start + chunk_size
        chunks.append(text[start:end])
        start = end - overlap

    return chunks

def hybrid_embedding(file_name: str):
    with open(file_name, "r", encoding="utf-8") as f:
        raw_text = f.read()

    chunks = chunk_text(raw_text, CHUNK_SIZE, CHUNK_OVERLAP)

    embeddings = vo.embed(
    texts=chunks,
    model="voyage-3.5"
    ).embeddings

    embeddings = np.array(embeddings, dtype="float32")

    embeddings = np.array(embeddings, dtype="float32")

    dim = embeddings.shape[1]
    index = faiss.IndexFlatL2(dim)
    index.add(embeddings)

    tokenized_chunks = [c.lower().split() for c in chunks]
    bm25 = BM25Okapi(tokenized_chunks)

    with open(f"{Path(file_name).stem}_hybrid_chunks.pkl", "wb") as f:
        pickle.dump(chunks,f)

    with open(f"{Path(file_name).stem}_bm25.pkl", "wb") as f:
        pickle.dump(bm25, f)

    faiss.write_index(index, f"{Path(file_name).stem}_hybrid.index")


if __name__ == "__main__":
    hybrid_embedding("bai2.txt")