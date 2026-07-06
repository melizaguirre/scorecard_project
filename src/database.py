import mysql.connector

def get_connection():
    return mysql.connector.connect(
        host="127.0.0.1",
        user="scorecard_user",
        password="1234",
        database="scorecard_db",
        port=3306
    )