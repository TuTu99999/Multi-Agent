from sql.connect_db import connect

def get_all_project_id():
    mydb, mycusor = connect()

    query = """SELECT * FROM project_id;"""

    mycusor.execute(query)

    result = mycusor.fetchall()

    mydb.close()
    mycusor.close()

    return result

if __name__ == "__main__":
    get_all_project_id()