from sql.connect_db import connect

def insert_user(user_id:str, account:str, password: str):
    try:
        mydb, mycursor = connect()

        query = """INSERT INTO users(id, account, password) VALUES (%s,%s,%s)"""

        values = (user_id, account, password)

        mycursor.execute(query, values)

        mydb.commit()

        mydb.close()
        mycursor.close()
    except Exception as err:
        print(err)