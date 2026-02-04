import mysql.connector

def get_db_connection():
    try:
        connection = mysql.connector.connect(
            host="127.0.0.1",
            user="root",
            password="TN75x5152",
            database="e-com"
        )
        return connection
    except Exception as e:
        print("Database error:", e)
        return None
