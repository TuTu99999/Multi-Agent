from sql.connect_db import connect

def get_all_chats(id: str):
    mydb, mycursor = connect()
    query = """SELECT * FROM chat_history WHERE project_id = %s ORDER BY created_at DESC"""
    mycursor.execute(query,(id,))

    result = mycursor.fetchall()

    mydb.close()
    mycursor.close()

    print(result)
    return result

if __name__ == "__main__":
    get_all_chats("0a1d143f")