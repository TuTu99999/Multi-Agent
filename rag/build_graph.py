import pickle
import networkx as nx
import numpy as np
from pathlib import Path
from rag.vo_embedd_graph import embed_texts
def load_document(path: str) -> str:
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


def chunk_text(text, max_words=200):
    words = text.split()
    chunks = []
    for i in range(0, len(words), max_words):
        chunk = " ".join(words[i:i + max_words])
        chunks.append(chunk)
    return chunks

def cosine(a, b):
    return np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b))

def build_graph(chunks, embeddings, sim_threshold=0.75):
    graph = nx.Graph()

    # Add nodes
    for i, (chunk, emb) in enumerate(zip(chunks, embeddings)):
        graph.add_node(
            i,
            content=chunk,
            embedding=emb
        )

    # 1️⃣ Sequence edges (BẮT BUỘC cho 1 document)
    for i in range(len(chunks) - 1):
        graph.add_edge(i, i + 1, type="sequence")

    # 2️⃣ Semantic edges
    for i in range(len(chunks)):
        for j in range(i + 2, len(chunks)):  # skip neighbors
            sim = cosine(embeddings[i], embeddings[j])
            if sim > sim_threshold:
                graph.add_edge(i, j, type="semantic", weight=sim)

    return graph

def save_graph(file_name: str):
    doc = load_document(file_name)
    chunks = chunk_text(doc)

    embeddings = embed_texts(chunks)

    graph = build_graph(chunks, embeddings)

    with open(f"{Path(file_name).stem}_chunks.pkl", "wb") as f:
        pickle.dump(chunks,f)

    with open(f"{Path(file_name).stem}_graph.pkl", "wb") as f:
        pickle.dump(graph,f)

if __name__ == "__main__":
    save_graph("bai3.txt")