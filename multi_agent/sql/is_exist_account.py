from sql.connect_db import connect

def check_exist_account(account: str) -> bool:
    mydb, mycursor = connect()
    query = "SELECT COUNT(*) FROM users WHERE account = %s"
    mycursor.execute(query, (account,))
    count = mycursor.fetchone()[0]
    mydb.close()
    mycursor.close()

    return count > 0