"""阶段六（1/2）：创建 Power BI 专用语义层视图并校验。

执行：
    python scripts/build_bi_views.py
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import pymysql  # noqa: E402

from src.config import DB_HOST, DB_NAME, DB_PORT, ROOT_PASSWORD, ROOT_USER  # noqa: E402

SQL_FILE = ROOT / "sql" / "04_powerbi_views.sql"
EXPECTED = ["bi_dim_contract", "bi_dim_internet", "bi_dim_payment", "bi_dim_tenure",
            "bi_fact_customer", "bi_kpi_overview"]


def main() -> None:
    sql_text = SQL_FILE.read_text(encoding="utf-8")
    conn = pymysql.connect(
        host=DB_HOST, port=DB_PORT, user=ROOT_USER, password=ROOT_PASSWORD,
        database=DB_NAME, charset="utf8mb4", autocommit=True,
        client_flag=pymysql.constants.CLIENT.MULTI_STATEMENTS,
    )
    try:
        with conn.cursor() as cur:
            cur.execute(sql_text)
            while cur.nextset():
                pass
        print(f"[OK] 已执行 {SQL_FILE.name}")

        with conn.cursor() as cur:
            for name in EXPECTED:
                cur.execute(f"SELECT COUNT(*) FROM {name}")
                print(f"       {name:20} 行数 {cur.fetchone()[0]:,}")

            cur.execute("SELECT * FROM bi_kpi_overview")
            cols = [d[0] for d in cur.description]
            row = dict(zip(cols, cur.fetchone()))
        print("[INFO] KPI 对账：")
        for k, v in row.items():
            print(f"       {k:26} {v}")
    finally:
        conn.close()

    # 与阶段三的已知真值交叉核对
    assert row["total_customers"] == 7043, "客户数不符"
    assert row["churned_customers"] == 1869, "流失数不符"
    assert abs(float(row["monthly_revenue"]) - 456116.60) < 0.01, "月费合计不符"
    assert abs(float(row["churn_rate_pct"]) - 26.54) < 0.01, "流失率不符"
    print("[OK] 与阶段三结果一致，Power BI 数据源就绪")


if __name__ == "__main__":
    main()
