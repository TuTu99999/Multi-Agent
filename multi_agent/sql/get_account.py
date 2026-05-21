from sql.connect_db import connect

def get_decode_pwd(acc: str) -> str:
    mydb, mycursor = connect()

    query = """SELECT password FROM users WHERE account = %s LIMIT 1"""
    mycursor.execute(query,(acc,))
    row = mycursor.fetchone()

    mydb.close()
    mycursor.close()
    return row[0]