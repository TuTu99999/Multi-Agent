import asyncio
from autogen_agentchat.ui import Console
from sql.insert_chat_history import insert_chat_history
from sql.insert_projectid import insert_project_id
from sql.get_all_chat_content import add_memory
from agents.orchestrator_agent import create_orchestrator_agent
from agents.planner_agent import create_planner_agent
from agents.reconnaissance_agent import create_reconnaissance_agent
from agents.analyzer_agent import create_analyzer_agent
from agents.research_agent import create_research_agent
from agents.summary_agent import create_summary_agent
from groupchat.group1 import create_group1
from autogen_core.models import UserMessage
from autogen_core.memory import ListMemory
import config
import uuid
from api.app import sio

def safe_serialize(obj):
    if isinstance(obj, str):
        return obj
    return str(obj)


async def answer_question(question: str, project_id: str = None):
    memory = ListMemory()
    if project_id is None:
        project_id = str(uuid.uuid4())[:8]
        insert_project_id(project_id)
        print(f"project id moi duoc tao: {project_id}")
    else:
        print(f"su dung project id: {project_id}")
        memory = await add_memory(project_id)


    config.projectid = project_id

    planner = create_planner_agent(memory)
    reconnaissance = create_reconnaissance_agent(memory)
    orchestrator = create_orchestrator_agent()
    analyzer = create_analyzer_agent(memory)
    research = create_research_agent(memory)
    summary = create_summary_agent(memory)
    team1 = create_group1(planner,research, summary)
    await main(projectid=project_id, team1=team1, orchestrator=orchestrator, question=question)

async def main(projectid, team1, orchestrator, question):
    chat_id = str(uuid.uuid4())[:8]
    insert_chat_history(chat_id,projectid, question, "user")
    task = question
    print(f"task: {task}")
    resp = await orchestrator.run(task=task)
    print(resp.messages[-1].content)
    chat_id = str(uuid.uuid4())[:8]

    if resp.messages[-1].content == "1":
        print("team1")
        stream = team1.run_stream(task=task)

        async for event in stream:
            chat_id = str(uuid.uuid4())[:8]
            sender = (
                getattr(event, "sender_name", None)
                or getattr(event, "sender", None)
                or getattr(event, "source", "unknown")
            )

            # ✅ Lấy nội dung an toàn (nếu là TaskResult thì lấy result)
            content = getattr(event, "content", None) or getattr(event, "result", None)

            if content and sender != "user":
                insert_chat_history(chat_id, projectid, content, sender)
                print(f"💬 [{sender}]: {content}")
                sio.emit("chat_message", {"user": sender, "msg": safe_serialize(content)})
            else:
                # Debug — bỏ qua các event không có nội dung
                print(f"⚙️ Bỏ qua event không có content ({type(event).__name__})")

        await asyncio.sleep(0.1)

    if resp.messages[-1].content == "0":
        sio.emit("chat_message", {"user": "system", "msg": "câu hỏi của bạn không liên quan gì đến bảo vệ hệ thống"})

if __name__ == "__main__":
    asyncio.run(answer_question("phan tich ten mien google.com","0a1d143f"))