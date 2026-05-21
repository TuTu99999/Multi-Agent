from sql.connect_db import connect

def insert_document_chat_history(idchat_history:str ,project_id: str, content: str, name: str):
    try:
        mydb, mycursor = connect()
        query = """
            INSERT INTO project.document_chat_history
            (iddocument_chat_history, document_id, content, name)
            VALUES (%s, %s, %s, %s);
        """
        values = (idchat_history, project_id, content, name)
        mycursor.execute(query, values)

        mydb.commit()

        mydb.close()
        mycursor.close()

    except Exception as err:
        print(f"Error: {err}")

if __name__ == "__main__":
    insert_document_chat_history("bai1.txt","test1234","Hello world","user1")