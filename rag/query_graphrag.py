import pickle
import numpy as np
from pathlib import Path

from model_client import model_client
from autogen_core.models import UserMessage
import asyncio

from rag.vo_embedd_graph import embed_texts
import uuid
from sql.insert_document_chat_history import insert_document_chat_history

def cosine(a, b):
    return np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b))

def graph_rag_query(graph, chunks, question, hops=2, top_k=1):
    # Embed question
    q_emb = embed_texts([question])[0]

    # Find seed chunk
    sims = []
    for node in graph.nodes:
        sim = cosine(q_emb, graph.nodes[node]["embedding"])
        sims.append((sim, node))

    sims.sort(reverse=True)
    seed_nodes = [node for _, node in sims[:top_k]]

    # Traverse graph
    visited = set(seed_nodes)
    frontier = seed_nodes

    for _ in range(hops):
        next_frontier = []
        for node in frontier:
            for neighbor in graph.neighbors(node):
                if neighbor not in visited:
                    visited.add(neighbor)
                    next_frontier.append(neighbor)
        frontier = next_frontier

    # Aggregate context
    context = "\n".join(
        graph.nodes[n]["content"]
        for n in sorted(visited)
    )

    return context

async def main(prompt: str):
    result = await model_client.create([UserMessage(content= prompt, source ="user")])
    print("result: ", result)
    return result

async def graph_query(file_name: str, question: str):
    with open(f"{Path(file_name).stem}_chunks.pkl", "rb") as f:
        chunks = pickle.load(f)

    with open(f"{Path(file_name).stem}_graph.pkl", "rb") as f:
        graph = pickle.load(f)

    context = graph_rag_query(
        graph,
        chunks,
        question,
        hops=2
    )

    prompt = f"""
    ban la chuyen gia AI
    CONTEXT: {context}
    QUESTION: {question} """

    result = await main(prompt)

    insert_document_chat_history(str(uuid.uuid4())[:8],result.content, "agent")

    return result

if __name__ == "__main__":
    asyncio.run(graph_query("bai3.txt", """
40. Products have now been developed which can convey more information than Shannon had anticipated as
possible."""))