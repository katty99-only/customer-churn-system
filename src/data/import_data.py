"""阶段三（2/2）：把清洗后的宽表拆成四张业务表并导入 MySQL。

设计要点
--------
1. 幂等：先 TRUNCATE 再插入，可反复执行不产生重复数据。
2. 事务：全部成功才提交，中途失败整体回滚，不留半张表。
3. 核对：导入后逐表比对行数与 Python 侧统计值（流失人数、金额合计），防止串行/丢行。

运行：
    python -m src.data.import_data
"""
from __future__ import annotations

import time

import pandas as pd

from src.data.load_data import load_processed
from src.db import get_connection, table_counts

BATCH = 1000


def _rows_customers(df: pd.DataFrame) -> list[tuple]:
    return [
        (
            r.customerID, r.gender, int(r.SeniorCitizen), r.SeniorCitizen_label,
            r.Partner, r.Dependents, int(r.tenure), r.TenureBucket,
        )
        for r in df.itertuples(index=False)
    ]


def _rows_services(df: pd.DataFrame) -> list[tuple]:
    return [
        (
            r.customerID, r.PhoneService, r.MultipleLines, r.InternetService, int(r.HasInternet),
            r.OnlineSecurity, r.OnlineBackup, r.DeviceProtection, r.TechSupport,
            r.StreamingTV, r.StreamingMovies, int(r.ServiceCount),
        )
        for r in df.itertuples(index=False)
    ]


def _rows_billing(df: pd.DataFrame) -> list[tuple]:
    return [
        (
            r.customerID, r.Contract, int(r.ContractMonths), r.PaperlessBilling, r.PaymentMethod,
            round(float(r.MonthlyCharges), 2), round(float(r.TotalCharges), 2),
            round(float(r.AvgMonthlyValue), 4),
        )
        for r in df.itertuples(index=False)
    ]


def _rows_labels(df: pd.DataFrame) -> list[tuple]:
    return [
        (r.customerID, r.Churn, int(r.ChurnFlag), int(r.IsNewCustomer))
        for r in df.itertuples(index=False)
    ]


def import_all(df: pd.DataFrame | None = None) -> dict:
    df = load_processed() if df is None else df
    t0 = time.time()

    with get_connection() as conn:
        try:
            with conn.cursor() as cur:
                cur.execute("SET FOREIGN_KEY_CHECKS=0")
                for tbl in ["churn_labels", "billing", "services", "customers"]:
                    cur.execute(f"TRUNCATE TABLE {tbl}")
                cur.execute("SET FOREIGN_KEY_CHECKS=1")

                cur.executemany(
                    "INSERT INTO customers (customer_id, gender, senior_citizen, senior_label, "
                    "partner, dependents, tenure, tenure_bucket) VALUES (%s,%s,%s,%s,%s,%s,%s,%s)",
                    _rows_customers(df),
                )
                cur.executemany(
                    "INSERT INTO services (customer_id, phone_service, multiple_lines, internet_service, "
                    "has_internet, online_security, online_backup, device_protection, tech_support, "
                    "streaming_tv, streaming_movies, service_count) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                    _rows_services(df),
                )
                cur.executemany(
                    "INSERT INTO billing (customer_id, contract, contract_months, paperless_billing, "
                    "payment_method, monthly_charges, total_charges, avg_monthly_value) "
                    "VALUES (%s,%s,%s,%s,%s,%s,%s,%s)",
                    _rows_billing(df),
                )
                cur.executemany(
                    "INSERT INTO churn_labels (customer_id, churn_status, churn_flag, is_new_customer) "
                    "VALUES (%s,%s,%s,%s)",
                    _rows_labels(df),
                )
            conn.commit()
        except Exception:
            conn.rollback()
            raise

    elapsed = time.time() - t0
    counts = table_counts()

    # ---------- 交叉核对：MySQL vs pandas ----------
    expects = {
        "customers": len(df),
        "services": len(df),
        "billing": len(df),
        "churn_labels": len(df),
        "流失人数": int(df["ChurnFlag"].sum()),
        "累计费用合计(两位小数)": round(float(df["TotalCharges"].sum()), 2),
        "月费合计(两位小数)": round(float(df["MonthlyCharges"].sum()), 2),
    }

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT SUM(churn_flag), ROUND(SUM(total_charges),2), ROUND(SUM(monthly_charges),2) "
                        "FROM churn_labels l JOIN billing b USING(customer_id)")
            churn_sum, total_sum, monthly_sum = cur.fetchone()

    actuals = {
        "流失人数": int(churn_sum),
        "累计费用合计(两位小数)": float(total_sum),
        "月费合计(两位小数)": float(monthly_sum),
    }

    print("=" * 56)
    print(f"{'对象':<26}{'期望':>14}{'实际':>14}")
    print("-" * 56)
    ok = True
    for k in ["customers", "services", "billing", "churn_labels"]:
        flag = counts[k] == expects[k]
        ok &= flag
        print(f"{k:<26}{expects[k]:>14,}{counts[k]:>14,} {'OK' if flag else 'MISMATCH'}")
    for k, exp in expects.items():
        if k in counts:
            continue
        act = actuals[k]
        flag = abs(float(exp) - float(act)) < 0.01
        ok &= flag
        print(f"{k:<26}{exp:>14,.2f}{act:>14,.2f} {'OK' if flag else 'MISMATCH'}")
    print("=" * 56)
    print(f"耗时 {elapsed:.2f}s，数据核对：{'全部一致' if ok else '存在差异'}")
    assert ok, "导入核对失败"
    return counts


if __name__ == "__main__":
    import_all()
