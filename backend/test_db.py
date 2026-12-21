from app.database.connection import get_connection

try:
    conn=get_connection()

    print("postgre sql is connected successfully")

    conn.close()
except Exception as e:
    print("Database connection failed: ",e)