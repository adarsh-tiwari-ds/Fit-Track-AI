import os
import pymysql
from getpass import getpass

_mysql_password = None


def get_connection():
    global _mysql_password

    try:
        # CLOUD DATABASE: Render + TiDB
        db_host = os.getenv("DB_HOST")

        if db_host:
            db_password = os.getenv("DB_PASSWORD")
            ca_path = os.getenv(
                "DB_SSL_CA",
                "/etc/secrets/isrgrootx1.pem"
            )

            if not db_password:
                raise ValueError("DB_PASSWORD environment variable is missing.")

            connection = pymysql.connect(
                host=db_host,
                user=os.getenv("DB_USER"),
                password=db_password,
                database=os.getenv("DB_NAME", "fittrack_ai"),
                port=int(os.getenv("DB_PORT", "4000")),
                ssl_ca=ca_path,
                ssl_verify_cert=True,
                ssl_verify_identity=True,
                connect_timeout=15,
                charset="utf8mb4"
            )

        # LOCAL DATABASE: Windows MySQL
        else:
            if _mysql_password is None:
                _mysql_password = getpass(
                    "Enter MySQL root password: "
                )

            connection = pymysql.connect(
                host="localhost",
                user="root",
                password=_mysql_password,
                database="fittrack_ai",
                port=3306,
                charset="utf8mb4"
            )

        print("Database Connected Successfully!")
        return connection

    except (pymysql.MySQLError, ValueError, OSError) as error:
        print("Database Connection Failed:", error)
        return None


if __name__ == "__main__":
    db = get_connection()

    if db:
        db.close()
        print("Connection Closed!")