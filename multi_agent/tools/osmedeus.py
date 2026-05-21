import subprocess

import sys
import os

import asyncio
from rag.embedding import text_embedding
from rag.build_graph import save_graph
from rag.hybrid_embedding import hybrid_embedding


sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__),'..')))

from api.app import sio
from sql.insert_document_id import insert_document_id

async def scan_osmedeus(url: str):
    scan = subprocess.Popen(
        ["osmedeus","scan","-f", "fast", "-t",url],
        stdout=subprocess.PIPE,
        stderr = subprocess.STDOUT,
        text = True,
        bufsize = 1
    )

    with open("scan_output.txt","w", encoding="utf-8") as f:
        for line in scan.stdout:
            print(line, end="")

            f.write(line)
            f.flush()

            sio.emit("chat_message", {"user": "osmedeus", "msg": line})

    scan.wait()

    insert_document_id("scan_output.txt")

    text_embedding("scan_output.txt")
    save_graph("scan_output.txt")
    hybrid_embedding("scan_output.txt")

    with open("scan_output.txt","r", encoding="utf-8") as f:
        full_text = f.read()

    return full_text
    return None

if __name__ == "__main__":
    asyncio.run(scan_osmedeus("actvn.edu.vn"))