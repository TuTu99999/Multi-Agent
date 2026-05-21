from sql.connect_db import connect

def delete_document_id(document_id: str):
    try:
        mydb, mycursor = connect()

        sql = "DELETE FROM document_id WHERE iddocument_id = %s"
        mycursor.execute(sql, (document_id,))

        mydb.commit()

        print(f"Đã xoá thành công: {document_id}")

        mycursor.close()
        mydb.close()

    except Exception as err:
        print(f"Error: {err}")


if __name__ == "__main__":
    delete_document_id("bai1.txt")