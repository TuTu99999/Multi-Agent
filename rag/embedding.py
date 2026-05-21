from ultis.remove_ansi import remove_ansi
from ultis.chunk_text import chunk_text
from ultis.get_filename import get_filename_without_extension

import faiss
import numpy as np

from rag.vo_embedd import embed

def text_embedding(file_name: str):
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

    embeding = embed(all_chunks)

    dimension = len(embeding[0])
    index = faiss.IndexFlatL2(dimension)

    index.add(np.array(embeding).astype("float32"))

    faiss.write_index(index,get_filename_without_extension(file_name)+ ".index")

if __name__ == "__main__":
    text_embedding("scan_output.txt")