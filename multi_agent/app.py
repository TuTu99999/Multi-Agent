from route.answer import answer_question
from pydantic import BaseModel
from model_client import model_client

from rag.embedding import text_embedding
from rag.build_graph import save_graph
from rag.hybrid_embedding import hybrid_embedding

import socketio
import dotenv
import os
import glob
from pathlib import Path

from starlette.responses import JSONResponse

from route.rag_route import query_rag_graphrag


dotenv.load_dotenv()

sio = socketio.Client()

class Question(BaseModel):
    question: str
    project_id: str = None

@sio.event
def connect():
    print("connected to server")

@sio.on("chat_message")
def on_message(data):
    print(f"{data['user']}: {data['msg']}")

sio.connect("http://"+ os.environ["IP"] + ":" + os.environ["PORT"])

from fastapi.middleware.cors import CORSMiddleware
from fastapi import FastAPI, HTTPException, status, File, UploadFile
from uvicorn import run as app_run
from fastapi.responses import Response
from starlette.responses import RedirectResponse

app = FastAPI()
origins = ["*"]

app.add_middleware(
    CORSMiddleware,
    allow_origins = origins,
    allow_credentials= True,
    allow_methods = ["*"],
    allow_headers = ["*"]
)

@app.on_event("shutdown")
async def shutdown_event():
    await model_client.close()

@app.get("/")
def test_api():
    return "test thanh cong"

@app.post("/question")
async def answer(data: Question):
    await answer_question(data.question,data.project_id)


class AccountForm(BaseModel):
    account: str
    pwd: str


from route.register_route import register_route

@app.post("/register")
async def register(form: AccountForm):
    result_message: str = await register_route(form.account, form.pwd)

    print(form.account)
    
    if result_message == "tai khoan da ton tai":
        raise HTTPException(status_code=status.HTTP_409_CONFLICT,
                            detail="tai khoan da ton tai")
    
    if result_message == "dang ky tai khoan thanh cong":
        return JSONResponse(
            status_code=status.HTTP_201_CREATED,
            content={"message": "tao tai khoan thanh cong"}
        )

from route.login_route import login_check

@app.post("/login")
async def login(form: AccountForm):
    message = await login_check(form.account, form.pwd)
    if message == "khong tim thay tai khoan":
        raise HTTPException(status_code=status.HTTP_409_CONFLICT,
                            detail= message)
    
    if message == "sai mat khau":
        raise HTTPException(status_code=status.HTTP_409_CONFLICT,
                            detail= message)
    
    if message == "dang nhap thanh cong":
        return JSONResponse(
            status_code=status.HTTP_202_ACCEPTED,
            content={"message": message}
        )
    
@app.get("/project_id")
async def get_projectid():
    from sql.get_all_projectid import get_all_project_id
    return get_all_project_id()

@app.post("/project_id/{id}")
async def get_chathistory(id: str):
    from sql.get_all_chats_byid import get_all_chats
    return get_all_chats(id=id)

@app.get("/documents")
async def get_all_txt_files():
    current_folder = os.getcwd()  # Lấy đường dẫn thư mục hiện tại
    # Tìm tất cả file .txt trong thư mục hiện tại
    txt_files = glob.glob(os.path.join(current_folder, "*.txt"))
    return [
        os.path.basename(f)
        for f in txt_files
        if os.path.basename(f) != "requirement.txt"
    ]

@app.post("/document/{file_name}")
async def get_document_content(file_name):
    with open(file_name, "r", encoding="utf-8") as f:
        return f.read()

@app.get("/document/content/{file_name}")
async def get_all_document_chat(file_name):
    from sql.get_all_chat_document import get_all_chats
    return get_all_chats(file_name)
    
    
class QuestionRequest(BaseModel):
    question: str

@app.post("/document/answer/{file_name}")
async def query_document(file_name: str, req: QuestionRequest):
    # result = await query(file_name, get_filename_without_extension(file_name) + ".index", req.question)
    result = await query_rag_graphrag(file_name, req.question)
    return result

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

@app.post("/upload-txt")
async def upload_txt(file: UploadFile = File(...)):
    from sql.insert_document_id import insert_document_id
    # 1️⃣ Kiểm tra file .txt
    if not file.filename.lower().endswith(".txt"):
        return JSONResponse(
            content={"error": "Only .txt files are allowed"},
            status_code=400
        )

    # 2️⃣ Đọc nội dung file
    content = await file.read()

    try:
        text_content = content.decode("utf-8")
    except UnicodeDecodeError:
        return JSONResponse(
            content={"error": "File must be UTF-8 encoded"},
            status_code=400
        )

    # 3️⃣ Lưu TRỰC TIẾP cạnh main.py
    file_path = os.path.join(BASE_DIR, file.filename)
    insert_document_id(file.filename)

    with open(file_path, "w", encoding="utf-8") as f:
        f.write(text_content)

    print("Saved to:", file_path)

    text_embedding(file_path)
    save_graph(file_path)
    hybrid_embedding(file_path)

    return {
        "message": "Upload successfully",
        "saved_to": file_path
    }

@app.delete("/document/{file_name}")
async def delete_document(file_name:str):
    from sql.delete_document_id import delete_document_id
    delete_document_id(file_name)
    name_file = Path(file_name).stem
    os.remove(file_name)
    os.remove(f"{name_file}_chunks.pkl")
    os.remove(f"{name_file}_graph.pkl")
    os.remove(f"{name_file}_bm25.pkl")
    os.remove(f"{name_file}_hybrid_chunks.pkl")
    os.remove(f"{name_file}_hybrid.index")
    os.remove(f"{name_file}.index")

    return {"message": "Delete Successfully"}

if __name__ == "__main__":
    app_run(app, host="0.0.0.0",port=8000)