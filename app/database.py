"""MySQL connection factory. Credentials are read from environment variables."""
import mysql.connector
from mysql.connector import Error
from app.config import DB_HOST, DB_NAME, DB_PASSWORD, DB_USER


class Database:
    def connect(self):
        return mysql.connector.connect(
            host=DB_HOST,
            user=DB_USER,
            password=DB_PASSWORD,
            database=DB_NAME,
            connection_timeout=5,
        )

    def ping(self) -> bool:
        connection = None
        try:
            connection = self.connect()
            return connection.is_connected()
        except Error:
            return False
        finally:
            if connection and connection.is_connected():
                connection.close()
