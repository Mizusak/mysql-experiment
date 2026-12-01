from contextlib import contextmanager
import pymysql
from mysql_task.config import DB_CONFIG


@contextmanager
def get_connection():
    conn = pymysql.connect(**DB_CONFIG)
    try:
        yield conn
    finally:
        conn.close()


def fetch_all(sql: str, prams: tuple | list = ()) -> list[tuple]:
    with get_connection () as conn:
        with conn.cursor() as cursor:
            cursor.execute(sql, prams)
            return cursor.fetchall()


def fetch_one(sql: str, params: tuple | list = ()) -> tuple | None:
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(sql, params)
            return cursor.fetchone()


def execute_write(sql: str, prams: tuple | list = ()) -> int:
    with get_connection() as conn:
        try:
            with conn.cursor() as cursor:
                affected = cursor.execute(sql, prams)
                conn.commit()
                return affected
        except Exception:
            conn.rollback()
            raise
