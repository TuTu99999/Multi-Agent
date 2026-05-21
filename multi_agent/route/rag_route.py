from agents.rag_orchestrator_agent import create_rag_orchestrator_agent
from ultis.get_filename import get_filename_without_extension
from rag.query_rag import query
from rag.query_graphrag import graph_query
from rag.query_hybrid_rag import hybrid_query
import joblib
import uuid
from sql.insert_document_chat_history import insert_document_chat_history

async def query_rag_graphrag(file_name: str,question: str):
    # rag_orchestrator = create_rag_orchestrator_agent()

    # resp = await rag_orchestrator.run(task= question)

    # print(resp.messages[-1].content)

    # if resp.messages[-1].content == "1":
    #     result = await query(file_name, get_filename_without_extension(file_name) + ".index", question)
    #     return result
    # elif resp.messages[-1].content == "2":
    #     result = await graph_query(file_name, question)
    #     return result
    # elif resp.messages[-1].content == "3":
    #     result = await hybrid_query(file_name, question)

    insert_document_chat_history(str(uuid.uuid4())[:8], file_name,question,"user")

    model = joblib.load("svm_tfidf_model.pkl")
    
    pred = model.predict([question])

    print(pred[0])

    if pred[0] == 1:
        result = await query(file_name, get_filename_without_extension(file_name) + ".index", question)
        return result
    elif pred[0] ==2:
        result = await graph_query(file_name, question)
        return result
    elif pred[0] == 3:
        result = await hybrid_query(file_name, question)
        return result
    
if __name__ == "__main__":
    import asyncio
    asyncio.run(query_rag_graphrag("bai1.txt","what is the main content"))
