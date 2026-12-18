"""项目级数据库配置。

优先级：环境变量 > 代码默认值。
这样本地开发开箱即用，CI/换机时又能通过环境变量覆盖。
"""
from __future__ import annotations

import os
from urllib.parse import quote_plus

DB_HOST = os.getenv("CHURN_DB_HOST", "127.0.0.1")
DB_PORT = int(os.getenv("CHURN_DB_PORT", "3307"))
DB_NAME = os.getenv("CHURN_DB_NAME", "churn_analytics")

# 应用账号（由 sql/00_init_database.sql 创建）
DB_USER = os.getenv("CHURN_DB_USER", "churn_app")
DB_PASSWORD = os.getenv("CHURN_DB_PASSWORD", "Churn@2026")

# 管理账号，仅用于建库、建表等 DDL
ROOT_USER = os.getenv("CHURN_DB_ROOT_USER", "root")
ROOT_PASSWORD = os.getenv("CHURN_DB_ROOT_PASSWORD", "")

CHARSET = "utf8mb4"


def app_url() -> str:
    # 密码可能含 @ / : 等保留字符，必须 URL 编码后再拼进连接串
    user = quote_plus(DB_USER)
    pwd = quote_plus(DB_PASSWORD)
    return (
        f"mysql+pymysql://{user}:{pwd}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
        f"?charset={CHARSET}"
    )


def root_url() -> str:
    pwd = f":{ROOT_PASSWORD}" if ROOT_PASSWORD else ""
    return f"mysql+pymysql://{ROOT_USER}{pwd}@{DB_HOST}:{DB_PORT}/?charset={CHARSET}"
