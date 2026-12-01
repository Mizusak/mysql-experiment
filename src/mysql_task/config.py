from getpass import getpass

BASE_DB_CONFIG = {
    "host": "127.0.0.1",
    "port": 3306,
    "database": "student_course_db",
    "charset": "utf8mb4",
}

_RUNTIME_CONFIG: dict[str, object] | None = None


def prompt_db_config(force: bool = False) -> dict[str, object]:
    """交互式获取本地 MySQL 连接配置（会话内缓存）"""
    global _RUNTIME_CONFIG
    if _RUNTIME_CONFIG is not None and not force:
        return _RUNTIME_CONFIG

    print("\n--- 连接本地 MySQL 数据库 ---")
    host_raw = input(f"主机 [{BASE_DB_CONFIG['host']}]: ").strip()
    port_raw = input(f"端口 [{BASE_DB_CONFIG['port']}]: ").strip()
    db_raw = input(f"数据库名 [{BASE_DB_CONFIG['database']}]: ").strip()
    user_raw = input("用户名 [root]: ").strip()
    password = getpass("密码（输入时不显示，直接回车为空密码）: ")

    port = int(port_raw) if port_raw else int(BASE_DB_CONFIG["port"])

    _RUNTIME_CONFIG = {
        "host": host_raw or BASE_DB_CONFIG["host"],
        "port": port,
        "database": db_raw or BASE_DB_CONFIG["database"],
        "user": user_raw or "root",
        "password": password,
        "charset": BASE_DB_CONFIG["charset"],
    }
    return _RUNTIME_CONFIG


def reset_db_config() -> None:
    """清除缓存的配置（例如认证失败后重新输入）"""
    global _RUNTIME_CONFIG
    _RUNTIME_CONFIG = None