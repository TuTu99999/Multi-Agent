import asyncio
from autogen_agentchat.ui import Console
from multi_agent.sql.insert_chat_history import insert_chat_history
from multi_agent.sql.insert_projectid import insert_project_id
from multi_agent.agents.orchestrator_agent import create_orchestrator_agent
from multi_agent.agents.planner_agent import create_planner_agent
from multi_agent.agents.reconnaissance_agent import create_reconnaissance_agent
from multi_agent.agents.analyzer_agent import create_analyzer_agent
from multi_agent.agents.research_agent import create_research_agent
from multi_agent.groupchat.group1 import create_group1
from autogen_core.models import UserMessage
from multi_agent import config
import click
import uuid

@click.command()
@click.option(
    "--projectid", default=None
)

def init_projectid(projectid) -> str:
    if projectid is None:
        projectid = str(uuid.uuid4())[:8]
        insert_project_id(projectid)
        print(f"project id moi duoc tao: {projectid}")
    else:
        print(f"su dung project id: {projectid}")

    url = input("nhap url ma ban muon scan: ")

    config.projectid = projectid
    config.url = url

    planner = create_planner_agent()
    reconnaissance = create_reconnaissance_agent()
    orchestrator = create_orchestrator_agent()
    analyzer = create_analyzer_agent()
    research = create_research_agent()
    team1 = create_group1(planner,reconnaissance,analyzer,research)

    asyncio.run(main(projectid=projectid, url = url, team1=team1,orchestrator=orchestrator))

async def main(projectid, url, team1, orchestrator):
    task = input("nhap task ban muon giao: ")
    question = task + ", url: "+ url
    print(f"question: {question}")
    resp = await orchestrator.run(task=question)
    print(resp.messages[-1].content)
    chat_id = str(uuid.uuid4())[:8]
    insert_chat_history(chat_id,projectid,resp.messages[-1].content,"orchestrator")

    if resp.messages[-1].content == "1":
        print("team1")
        stream = team1.run_stream(task=question)

        async for event in stream:
            chat_id = str(uuid.uuid4())[:8]
            sender = (
                getattr(event, "sender_name", None)
                or getattr(event, "sender", None)
                or getattr(event, "source", "unknown")
            )

            # ✅ Lấy nội dung an toàn (nếu là TaskResult thì lấy result)
            content = getattr(event, "content", None) or getattr(event, "result", None)

            if content:
                insert_chat_history(chat_id, projectid, content, sender)
                print(f"💬 [{sender}]: {content}")
            else:
                # Debug — bỏ qua các event không có nội dung
                print(f"⚙️ Bỏ qua event không có content ({type(event).__name__})")

        await asyncio.sleep(0.1)


if __name__ == "__main__":
    init_projectid()