from route.rag_route import query_rag_graphrag
from api.app import sio
import asyncio


async def summary_osmedeus(question: str):
    answer = await query_rag_graphrag("scan_output.txt", question)

    sio.emit("chat_message", {"user": "summary", "msg": answer.content})

    return answer.content

if __name__ == "__main__":
    asyncio.run(summary_osmedeus("Hãy tóm tắt kết quả phân tích tên miền \'google.com\' khi sử dụng Osmedeus, bao gồm các subdomain tìm thấy và những lỗ hổng bảo mật, nếu có."))