"""
Hybrid RAG - Single Document
Vector: Voyage Embedding + FAISS
Keyword: BM25
"""

import numpy as np
import faiss
import voyageai
from rank_bm25 import BM25Okapi
import pickle


from model_client import model_client
import asyncio
from autogen_core.models import UserMessage


# ================== CONFIG ==================
VOYAGE_API_KEY = "pa-a7hvwrO-bTC8TB42Ls3k3KeNnpg6SVWgKZoGPiWkFvI"
# DOCUMENT_PATH = "bai1.txt"

# CHUNK_SIZE = 400
# CHUNK_OVERLAP = 50

TOP_K = 5
ALPHA = 0.6   # 1.0 = chỉ vector | 0.0 = chỉ BM25
# # ============================================


# # ================== UTILS ==================
# def chunk_text(text, chunk_size=400, overlap=50):
#     chunks = []
#     start = 0
#     length = len(text)

#     while start < length:
#         end = start + chunk_size
#         chunks.append(text[start:end])
#         start = end - overlap

#     return chunks


def normalize_scores(scores):
    max_s = max(scores)
    min_s = min(scores)
    if max_s == min_s:
        return [1.0 for _ in scores]
    return [(s - min_s) / (max_s - min_s) for s in scores]


vo = voyageai.Client(api_key=VOYAGE_API_KEY)

# with open(DOCUMENT_PATH, "r", encoding="utf-8") as f:
#     raw_text = f.read()

# chunks = chunk_text(raw_text, CHUNK_SIZE, CHUNK_OVERLAP)
# print(f"[INFO] Total chunks: {len(chunks)}")

# embeddings = vo.embed(
#     texts=chunks,
#     model="voyage-3.5"
# ).embeddings

# embeddings = np.array(embeddings, dtype="float32")

# dim = embeddings.shape[1]
# index = faiss.IndexFlatL2(dim)
# index.add(embeddings)

# tokenized_chunks = [c.lower().split() for c in chunks]
# bm25 = BM25Okapi(tokenized_chunks)


# ================== HYBRID SEARCH ==================
def hybrid_search(query,index , bm25, chunks, top_k=5, alpha=0.6):
    # Vector search
    q_emb = vo.embed(
        texts=[query],
        model="voyage-3.5"
    ).embeddings

    q_emb = np.array(q_emb, dtype="float32")
    D, I = index.search(q_emb, top_k)

    vector_scores = [1 / (1 + d) for d in D[0]]
    vector_scores = normalize_scores(vector_scores)

    # BM25 search
    bm25_scores = bm25.get_scores(query.lower().split())
    bm25_scores = normalize_scores(bm25_scores)

    # Merge
    final_scores = []
    for i in range(len(chunks)):
        v = vector_scores[I[0].tolist().index(i)] if i in I[0] else 0
        b = bm25_scores[i]
        final_scores.append(alpha * v + (1 - alpha) * b)

    ranked_indices = np.argsort(final_scores)[::-1][:top_k]

    return [chunks[i] for i in ranked_indices]
# ==================================================


async def main(prompt: str):
    result = await model_client.create([UserMessage(content=prompt, source="user")])
    print(result)
    return result

# ================== DEMO ==================
if __name__ == "__main__":
    # with open(f"bai1_hybrid_chunks.pkl", "wb") as f:
    #     pickle.dump(chunks,f)

    # with open(f"bai1_bm25.pkl", "wb") as f:
    #     pickle.dump(bm25, f)

    # faiss.write_index(index, "bai1_hybrid.index")

    index = faiss.read_index("bai1_hybrid.index")

    with open("bai1_hybrid_chunks.pkl", "rb") as f:
        chunks = pickle.load(f)

    with open("bai1_bm25.pkl", "rb") as f:
        bm25 = pickle.load(f)


    query = input("Query: ")

    results = hybrid_search(query, index, bm25, chunks, TOP_K, ALPHA)

    # print("\n====== CONTEXT ======")
    # for i, r in enumerate(results, 1):
    #     print(f"\n--- Chunk {i} ---\n{r}")

    context = "\n\n".join(
    [f"[CHUNK {i}] {r}" for i, r in enumerate(results, 1)])

    prompt = f"""
    you are helpful AI
    CONTEXT: {context}
    QUERY: {query}
    """

    result = asyncio.run(main(prompt=prompt))

    print(result)