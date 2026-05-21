import socketio
import dotenv
import os

dotenv.load_dotenv()

sio = socketio.Client()

@sio.event
def connect():
    print("connected to server")

@sio.on("chat_message")
def on_message(data):
    print(f"{data['user']}: {data['msg']}")

sio.connect("http://"+ os.environ["IP"] + ":" + os.environ["PORT"])

