from ultis.remove_ansi import remove_ansi
from ultis.chunk_text import chunk_text

from model_client import model_client
import asyncio
from autogen_core.models import UserMessage

import faiss
import numpy as np

from rag.vo_embedd import embed

import uuid
from sql.insert_document_chat_history import insert_document_chat_history

async def answer(prompt: str):
    result = await model_client.create([UserMessage(content= prompt, source ="user")])
    print("result: ", result)
    return result

async def query(file_name: str, vector_db: str, query: str, k:int = 5):
    document = []

    with open(file_name, "r", encoding="utf-8") as f:
        document.append(remove_ansi(f.read()))

    all_chunks = []

    for doc in document:
        list_chunk = chunk_text(doc)
        if isinstance(list_chunk,list):
            for chunk in list_chunk:
                if isinstance(chunk,str) and chunk.strip():
                    all_chunks.append(chunk.strip())

    index = faiss.read_index(vector_db)

    query_emb = embed([query])[0]


    D, I = index.search(np.array([query_emb]).astype("float32"), k)

    retrieved_chunks = [all_chunks[i] for i in I[0]]

    context = """\n\n""".join(retrieved_chunks)

    prompt = f"""
    you are helpful AI
    CONTEXT: {context}
    QUERY: {query}
    """

    result = await answer(prompt=prompt)

    insert_document_chat_history(str(uuid.uuid4())[:8],file_name, result.content, "agent")

    return result

if __name__ == "__main__":
        asyncio.run(query("triet_hoc_chuong1.txt", "triet_hoc_chuong1.index","""CTriết học Mác – Lênin đã giải quyết vấn đề cơ bản của triết học như thế nào? 
CÂU 2: Vì sao mối quan hệ giữa vật chất và ý thức là vấn đề cơ bản của triết học?"""))