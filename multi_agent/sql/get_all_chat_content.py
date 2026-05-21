from sql.connect_db import connect
from autogen_core.memory import ListMemory, MemoryContent, MemoryMimeType
import asyncio

def get_all_chats(id: str):
    mydb, mycursor = connect()
    query = """SELECT content FROM chat_history WHERE project_id = %s ORDER BY created_at DESC"""
    mycursor.execute(query,(id,))

    result = mycursor.fetchall()

    mydb.close()
    mycursor.close()

    print(result)
    return result

async def add_memory(chat_id:str):
    memory = ListMemory()
    data = get_all_chats(chat_id)

    for item in data:
        await memory.add(
        MemoryContent(
            content=item[0],
            mime_type=MemoryMimeType.TEXT
        )
    )

    return memory


if __name__ == "__main__":
    memory = ListMemory()
    asyncio.run(add_memory("0a1d143f"))
