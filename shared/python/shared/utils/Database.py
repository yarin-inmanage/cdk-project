import logging
import mysql.connector
import os
from mysql.connector import Error, pooling, ClientFlag
from contextlib import contextmanager

logger = logging.getLogger(__name__)

DB_CONFIG = {
    'host': os.environ.get('DB_HOST'),
    'port': int(os.getenv("DB_PORT", "3306")),
    'user': os.environ.get('DB_USER'),
    'password': os.environ.get('DB_PASSWORD'),
    'database': os.environ.get('DB_DATABASE'),
    'client_flags': [ClientFlag.FOUND_ROWS],
}


class DatabaseError(Exception):
    pass


class Database:

    def __init__(self, pool_size: int = 5):
        try:
            self.pool = pooling.MySQLConnectionPool(
                pool_name="name",
                pool_size=pool_size,
                **DB_CONFIG
            )
        except Error as e:
            logger.exception("Failed to create connection pool")
            raise DatabaseError(f"Could not connect to database :{e}") from e

    @contextmanager
    def connection(self):
        conn = self.pool.get_connection()
        try:
            yield conn
            conn.commit()
        except Error as e:
            conn.rollback()
            logger.exception("Database error")
            raise DatabaseError(str(e))
        finally:
            conn.close()

    def fetch_all(self, query: str, params: dict = None):
        with self.connection() as conn:
            cursor = conn.cursor(dictionary=True)
            try:
                cursor.execute(query, params)
                return cursor.fetchall()
            finally:
                cursor.close()

    def fetch_one(self, query: str, params: dict = None):
        with self.connection() as conn:
            cursor = conn.cursor(dictionary=True)
            try:
                cursor.execute(query, params)
                return cursor.fetchone()
            finally:
                cursor.close()

    def execute(self, query: str, params: dict = None):
        with self.connection() as conn:
            cursor = conn.cursor()
            try:
                cursor.execute(query, params)
                return cursor.lastrowid
            finally:
                cursor.close()

    def execute_update(self, query, params=None) -> int:
        """For UPDATE/DELETE. Returns the number of affected rows."""
        with self.connection() as conn:
            cursor = conn.cursor()
            try:
                cursor.execute(query, params)
                return cursor.rowcount
            finally:
                cursor.close()
