import pymysql
from getpass import getpass

_mysql_password = None


def get_connection():

    global _mysql_password

    if _mysql_password is None:
        _mysql_password = getpass("Enter MySQL root password: ")

    try:
        connection = pymysql.connect(
            host="localhost",
            user="root",
            password=_mysql_password,
            database="fittrack_ai",
            port=3306
        )

        print("MySQL Connected Successfully!")
        return connection

    except pymysql.MySQLError as error:
        print("Database Connection Failed:", error)
        return None


if __name__ == "__main__":
    db = get_connection()

    if db:
        db.close()
        print("Connection Closed!")