"""数据库连接工具。"""
from __future__ import annotations

from contextlib import contextmanager

import pymysql
from sqlalchemy import create_engine

from src.config import DB_HOST, DB_NAME, DB_PASSWORD, DB_PORT, DB_USER, app_url


def get_engine():
    """SQLAlchemy 引擎（供 pandas.read_sql 使用）。"""
    return create_engine(app_url(), pool_pre_ping=True, pool_recycle=3600)


@contextmanager
def get_connection(database: str | None = None):
    """原生 pymysql 连接，用于批量写入与多语句执行。"""
    conn = pymysql.connect(
        host=DB_HOST,
        port=DB_PORT,
        user=DB_USER,
        password=DB_PASSWORD,
        database=database if database is not None else DB_NAME,
        charset="utf8mb4",
        autocommit=False,
        client_flag=pymysql.constants.CLIENT.MULTI_STATEMENTS,
    )
    try:
        yield conn
    finally:
        conn.close()


def table_counts() -> dict[str, int]:
    """返回四张表的数据量，用于导入后核对。"""
    engine = get_engine()
    out: dict[str, int] = {}
    with engine.connect() as conn:
        from sqlalchemy import text

        for tbl in ["customers", "services", "billing", "churn_labels"]:
            out[tbl] = int(conn.execute(text(f"SELECT COUNT(*) FROM {tbl}")).scalar_one())
    return out
