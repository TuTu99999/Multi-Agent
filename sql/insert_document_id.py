from sql.connect_db import connect

def insert_document_id(project_id: str):
    try:
        mydb,mycursor = connect()

        mycursor.execute("INSERT INTO `project`.`document_id` (`iddocument_id`) VALUES ('"+project_id+"');")
        mydb.commit()
        mycursor.close()
        mydb.close()
    except Exception as err:
        print(f"Error: {err}")

if __name__ == "__main__":
    insert_document_id("bai1.txt")