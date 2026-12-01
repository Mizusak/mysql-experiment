from contextlib import contextmanager
import pymysql
from mysql_task.config import prompt_db_config, reset_db_config


@contextmanager
def get_connection():
    cfg = prompt_db_config()
    try:
        conn = pymysql.connect(**cfg)
    except pymysql.err.OperationalError as e:
        # 账号/密码错误或连接参数有误时重置缓存，方便下次重新输入
        if e.args and e.args[0] == 1045:
            reset_db_config()
        raise
    try:
        yield conn
    finally:
        conn.close()


def fetch_all(sql: str, params: tuple | list = ()) -> list[tuple]:
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(sql, params)
            return list(cursor.fetchall())


def fetch_one(sql: str, params: tuple | list = ()) -> tuple | None:
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(sql, params)
            return cursor.fetchone()


def execute_write(sql: str, params: tuple | list = ()) -> int:
    with get_connection() as conn:
        try:
            with conn.cursor() as cursor:
                affected = cursor.execute(sql, params)
            conn.commit()
            return affected
        except Exception:
            conn.rollback()
            raise


def check_connection() -> None:
    """校验当前数据库配置是否可用"""
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()