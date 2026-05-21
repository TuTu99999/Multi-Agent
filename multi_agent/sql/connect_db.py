import mysql.connector

def connect():
  mydb = mysql.connector.connect(
    host="127.0.0.1",
    user="pythonuser",
    password="MyPassw0rd!",
    database="project"
  )

  mycursor = mydb.cursor()

  return mydb, mycursor