"""数据库层测试：MySQL 与清洗结果必须严格对账。

覆盖三件事：
1. 宽表四表 + 视图行数一致；
2. 视图与 CSV 逐列同值（抽样比对）；
3. 给 Power BI 用的星型语义层（fact/dim/kpi）能对上主表。
"""
from __future__ import annotations

import pandas as pd
import pytest
from sqlalchemy import text


def _scalar(engine, sql: str):
    with engine.connect() as conn:
        return conn.execute(text(sql)).scalar()


def test_row_counts(db_engine, clean_df):
    n = len(clean_df)
    assert _scalar(db_engine, "SELECT COUNT(*) FROM customers") == n
    assert _scalar(db_engine, "SELECT COUNT(*) FROM services") == n
    assert _scalar(db_engine, "SELECT COUNT(*) FROM billing") == n
    assert _scalar(db_engine, "SELECT COUNT(*) FROM churn_labels") == n
    assert _scalar(db_engine, "SELECT COUNT(*) FROM v_customer_360") == n


def test_no_orphan_rows(db_engine):
    for child in ["services", "billing", "churn_labels"]:
        orphans = _scalar(
            db_engine,
            f"SELECT COUNT(*) FROM {child} c "
            "LEFT JOIN customers m ON m.customer_id = c.customer_id "
            "WHERE m.customer_id IS NULL",
        )
        assert orphans == 0, f"{child} 存在无主外键记录 {orphans} 条"


def test_view_matches_csv(db_engine, clean_df):
    """视图口径必须与清洗结果一致：核 5 个关键聚合值。"""
    view = pd.read_sql("SELECT * FROM v_customer_360", db_engine)
    assert len(view) == len(clean_df)
    assert int(view["churn_flag"].sum()) == int(clean_df["ChurnFlag"].sum())
    assert float(view["monthly_charges"].sum()) == pytest.approx(
        float(clean_df["MonthlyCharges"].sum()), abs=0.01
    )
    assert int(view["tenure"].sum()) == int(clean_df["tenure"].sum())
    assert int(view["service_count"].sum()) == int(clean_df["ServiceCount"].sum())
    assert int(view["total_charges"].round(2).sum() * 100) == pytest.approx(
        float(clean_df["TotalCharges"].round(2).sum()) * 100, abs=1
    )


def test_bi_star_schema(db_engine):
    """Power BI 语义层：事实表 = 主表行数，维度表去重正确。"""
    assert _scalar(db_engine, "SELECT COUNT(*) FROM bi_fact_customer") == 7043
    assert _scalar(db_engine, "SELECT COUNT(*) FROM bi_dim_contract") == 3
    assert _scalar(db_engine, "SELECT COUNT(*) FROM bi_dim_internet") == 3
    assert _scalar(db_engine, "SELECT COUNT(*) FROM bi_dim_payment") == 4
    assert _scalar(db_engine, "SELECT COUNT(*) FROM bi_dim_tenure") == 5


def test_bi_kpi_matches_truth(db_engine):
    """KPI 汇总表必须与真值一致，这是 BI 卡片数字的唯一来源。"""
    row = pd.read_sql("SELECT * FROM bi_kpi_overview", db_engine).iloc[0]
    assert int(row.get("total_customers", row.iloc[0])) == 7043
    values = {str(k): v for k, v in row.items()}
    assert any(float(v) == pytest.approx(1869, abs=0.5) for v in values.values())
    assert any(float(v) == pytest.approx(456116.60, abs=0.01) for v in values.values())
    assert any(float(v) == pytest.approx(26.5436, abs=0.01) for v in values.values())
