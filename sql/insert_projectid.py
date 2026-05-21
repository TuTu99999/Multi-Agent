from sql.connect_db import connect

def insert_project_id(project_id: str):
    try:
        mydb,mycursor = connect()

        mycursor.execute("INSERT INTO `project`.`project_id` (`idproject_id`) VALUES ('"+project_id+"');")
        mydb.commit()
        mycursor.close()
        mydb.close()
    except Exception as err:
        print(f"Error: {err}")

if __name__ == "__main__":
    insert_project_id("test1234")