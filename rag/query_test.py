import faiss
import voyageai
import numpy as np
import re
from model_client import model_client
import asyncio
from autogen_core.models import UserMessage


file_name = 'bai3.txt'
def remove_ansi(text):
    # 1. Xóa các chuỗi thoát ANSI (Mã màu, định dạng)
    ansi_escape = re.compile(r'\x1B(?:[@-Z\\-]|\[[0-?]*[ -/]*[@-~])')
    cleaned_text = ansi_escape.sub('', text)
    
    # 2. Xóa tất cả các ký tự KHÔNG PHẢI (Chữ cái, số, khoảng trắng, hoặc dấu xuống dòng)
    # Bao gồm dấu [ ] : - | ► và tất cả các ký tự đặc biệt khác.
    # [^a-zA-Z0-9\s]  -> Mọi thứ KHÔNG PHẢI là chữ, số, hoặc khoảng trắng (\s bao gồm \n)
    cleaned_text = re.sub(r'[^a-zA-Z0-9\s]+', ' ', cleaned_text)
    
    # 3. Lọc bỏ các dòng chỉ chứa khoảng trắng và các dòng trống, sau đó nối lại
    lines = cleaned_text.splitlines()
    non_empty_lines = [line.strip() for line in lines if line.strip()]
    
    if not non_empty_lines:
        return None
        
    # Chuẩn hóa khoảng trắng: Thay thế nhiều khoảng trắng thành một khoảng trắng duy nhất
    final_text = ' '.join(non_empty_lines)
    final_text = re.sub(r'\s+', ' ', final_text).strip()
    
    return final_text

document = []

with open(file_name, "r", encoding="utf-8") as f:
    document.append(remove_ansi(f.read()))

def chunk_text(text, chunk_size = 200, overlap=100):
    chunks = []
    for i in range(0, len(text), chunk_size - overlap):
        chunks.append(text[i:i+chunk_size])

    return chunks


all_chunks = []

for doc in document:
    list_chunk = chunk_text(doc)
    if isinstance(list_chunk,list):
        for chunk in list_chunk:
            if isinstance(chunk,str) and chunk.strip():
                all_chunks.append(chunk.strip())

index = faiss.read_index("bai3.index")

vo = voyageai.Client(api_key='pa-a7hvwrO-bTC8TB42Ls3k3KeNnpg6SVWgKZoGPiWkFvI')

def embed(texts):
    response = vo.embed(
        texts,
        model="voyage-3.5",
        input_type="document"
    )
    return response.embeddings

query = """Products have now been developed which can convey more information than Shannon had anticipated as
possible.
"""
query_emb = embed([query])[0]

k = 5

D, I = index.search(np.array([query_emb]).astype("float32"), k)

retrieved_chunks = [all_chunks[i] for i in I[0]]

context = """TRUE if the statement agrees with the information
FALSE if the statement contradic ts the information
NOT GIVEN if there is no information on this
\n\n""".join(retrieved_chunks)

prompt = f"""
ban la chuyen gia AI
CONTEXT: {context}
QUERY: {query}
"""

async def main():
    result = await model_client.create([UserMessage(content= prompt, source ="user")])
    print("result: ", result)
    await model_client.close()


if __name__ == "__main__":
    asyncio.run(main())