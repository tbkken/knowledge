import mysql.connector

try:
    connection = mysql.connector.connect(
        host='192.168.33.10',
        port=3306,
        user='root',
        password='123456'
    )

    if connection.is_connected():
        print("Database connection successful!")
        cursor = connection.cursor()
        cursor.execute("SHOW DATABASES")
        databases = cursor.fetchall()
        print("\nExisting databases:")
        for db in databases:
            print(f"  - {db[0]}")
        cursor.close()
        connection.close()
    else:
        print("Connection failed!")

except Exception as e:
    print(f"Error: {e}")
