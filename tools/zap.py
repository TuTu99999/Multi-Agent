import subprocess

import sys
import os

import asyncio

async def zapurl(url: str):
    process = await asyncio.create_subprocess_exec(
        "zap.sh",
        "-daemon",
        "-quickurl", url,
        "-quickout", "/tmp/myresults.xml",
        "-quickprogress",
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.STDOUT
    )

    while True:
        line = await process.stdout.readline()
        if not line:
            break
        print("[ZAP]", line.decode(), end="")

    await process.wait()

if __name__ == "__main__":
    asyncio.run(zapurl("actvn.edu.vn"))