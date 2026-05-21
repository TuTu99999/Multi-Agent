from sql.connect_db import connect

def insert_chat_history(idchat_history:str ,project_id: str, content: str, name: str):
    try:
        mydb, mycursor = connect()
        query = """
            INSERT INTO project.chat_history
            (idchat_history, project_id, content, name)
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
    insert_chat_history("1","test1234","Hello world","user1")