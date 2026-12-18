"""阶段三（1/2）：初始化数据库与表结构。

执行顺序：
    00_init_database.sql  -> 建库 + 应用账号 + 授权（用 root）
    01_schema.sql         -> 四张表 + 索引 + v_customer_360 视图（用 root）

为什么用 Python 执行而不是 mysql < file：
    项目路径含中文，MySQL 客户端的 source/< 重定向在中文路径下会报 Failed to open file。
    用 Python 读文件再执行，彻底绕开该问题，同时也方便纳入自动化流水线。

运行：
    python -m src.data.init_database
"""
from __future__ import annotations

import pymysql

from src.config import DB_HOST, DB_NAME, DB_PORT, ROOT_PASSWORD, ROOT_USER
from src.data.load_data import BASE_DIR

SQL_DIR = BASE_DIR / "sql"


def _execute_sql_file(path, database: str | None) -> None:
    """执行一个 .sql 文件（支持多语句）。"""
    sql_text = path.read_text(encoding="utf-8")
    conn = pymysql.connect(
        host=DB_HOST,
        port=DB_PORT,
        user=ROOT_USER,
        password=ROOT_PASSWORD,
        database=database,
        charset="utf8mb4",
        autocommit=True,
        client_flag=pymysql.constants.CLIENT.MULTI_STATEMENTS,
    )
    try:
        with conn.cursor() as cur:
            cur.execute(sql_text)
            while cur.nextset():
                pass
    finally:
        conn.close()
    print(f"[OK] 已执行 {path.name}")


def init() -> None:
    _execute_sql_file(SQL_DIR / "00_init_database.sql", None)
    _execute_sql_file(SQL_DIR / "01_schema.sql", DB_NAME)

    # 校验结构
    conn = pymysql.connect(
        host=DB_HOST, port=DB_PORT, user=ROOT_USER, password=ROOT_PASSWORD,
        database=DB_NAME, charset="utf8mb4",
    )
    try:
        with conn.cursor() as cur:
            cur.execute("SHOW TABLES")
            tables = [r[0] for r in cur.fetchall()]
            cur.execute(
                "SELECT TABLE_NAME, TABLE_TYPE FROM information_schema.TABLES "
                "WHERE TABLE_SCHEMA=%s ORDER BY TABLE_TYPE, TABLE_NAME",
                (DB_NAME,),
            )
            rows = cur.fetchall()
    finally:
        conn.close()

    print(f"[INFO] 库 {DB_NAME} 对象：")
    for name, typ in rows:
        print(f"       {typ:12} {name}")
    expected = {"customers", "services", "billing", "churn_labels"}
    assert expected.issubset(set(tables)), f"缺表：{expected - set(tables)}"
    print("[OK] 表结构校验通过")


if __name__ == "__main__":
    init()
