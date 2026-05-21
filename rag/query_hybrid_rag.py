from pathlib import Path
import faiss
import pickle
import voyageai
import numpy as np
import asyncio

from model_client import model_client
from autogen_core.models import UserMessage

import uuid
from sql.insert_document_chat_history import insert_document_chat_history

VOYAGE_API_KEY = "pa-a7hvwrO-bTC8TB42Ls3k3KeNnpg6SVWgKZoGPiWkFvI"

TOP_K = 5
ALPHA = 0.6   # 1.0 = chỉ vector | 0.0 = chỉ BM25

vo = voyageai.Client(api_key=VOYAGE_API_KEY)

def normalize_scores(scores):
    max_s = max(scores)
    min_s = min(scores)
    if max_s == min_s:
        return [1.0 for _ in scores]
    return [(s - min_s) / (max_s - min_s) for s in scores]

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

async def answer(prompt: str):
    result = await model_client.create([UserMessage(content= prompt, source ="user")])
    print("result: ", result)
    return result

async def hybrid_query(file_name: str, query: str):
    index = faiss.read_index(f"{Path(file_name).stem}_hybrid.index")
    
    with open(f"{Path(file_name).stem}_hybrid_chunks.pkl", "rb") as f:
        chunks = pickle.load(f)

    with open(f"{Path(file_name).stem}_bm25.pkl", "rb") as f:
        bm25 = pickle.load(f)

    results = hybrid_search(query, index, bm25, chunks, TOP_K, ALPHA)

    context = "\n\n".join(
    [f"[CHUNK {i}] {r}" for i, r in enumerate(results, 1)])

    prompt = f"""
    you are helpful AI
    CONTEXT: {context}
    QUERY: {query}
    """

    result = await answer(prompt)

    insert_document_chat_history(str(uuid.uuid4())[:8],file_name, result.content, "agent")    

    return result

if __name__ == "__main__":
    asyncio.run(hybrid_query("bai1.txt", "what is the main content?"))