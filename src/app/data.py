"""Streamlit 应用的数据层：MySQL 优先，CSV 兜底。

为什么要兜底：面试演示时对方未必能起 MySQL 实例，
只要 `data/processed/churn_clean.csv` 在，应用就能完整跑起来。
"""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

import joblib
import pandas as pd

from src.data.load_data import BASE_DIR, load_processed

MODEL_PATH = BASE_DIR / "models" / "churn_model.pkl"
META_PATH = BASE_DIR / "models" / "model_meta.json"
METRICS_PATH = BASE_DIR / "models" / "eval_metrics.json"
FIG_DIR = BASE_DIR / "reports" / "figures"

# 数据库视图字段 → 应用内统一列名（与 CSV 保持一致，便于两条路径无缝切换）
DB_RENAME = {
    "customer_id": "customerID",
    "senior_citizen": "SeniorCitizen",
    "senior_label": "SeniorCitizen_label",
    "partner": "Partner",
    "dependents": "Dependents",
    "tenure_bucket": "TenureBucket",
    "phone_service": "PhoneService",
    "multiple_lines": "MultipleLines",
    "internet_service": "InternetService",
    "has_internet": "HasInternet",
    "online_security": "OnlineSecurity",
    "online_backup": "OnlineBackup",
    "device_protection": "DeviceProtection",
    "tech_support": "TechSupport",
    "streaming_tv": "StreamingTV",
    "streaming_movies": "StreamingMovies",
    "service_count": "ServiceCount",
    "contract": "Contract",
    "contract_months": "ContractMonths",
    "paperless_billing": "PaperlessBilling",
    "payment_method": "PaymentMethod",
    "monthly_charges": "MonthlyCharges",
    "total_charges": "TotalCharges",
    "avg_monthly_value": "AvgMonthlyValue",
    "churn_status": "Churn",
    "churn_flag": "ChurnFlag",
    "is_new_customer": "IsNewCustomer",
}


@lru_cache(maxsize=1)
def load_customers() -> tuple[pd.DataFrame, str]:
    """返回 (客户宽表, 数据来源说明)。"""
    try:
        from src.db import get_engine

        engine = get_engine()
        df = pd.read_sql("SELECT * FROM v_customer_360", engine)
        df = df.rename(columns=DB_RENAME)
        source = "MySQL · churn_analytics.v_customer_360"
    except Exception as exc:  # noqa: BLE001 任何连接问题都退回 CSV
        df = load_processed()
        source = f"本地 CSV（MySQL 不可用：{type(exc).__name__}）"

    # 价值分层 / 月费分箱：无论来自 MySQL 还是 CSV，都在应用层按固定口径重算，
    # 保证两条数据路径出来的图完全一致（CSV 里的 MonthlyBucket 也是同一口径，重算不改变结论）
    #
    # 阈值 1500 / 4000 必须与 src/analysis/eda.py、src/report/build_report.py、Power BI 文档
    # 保持一致：A(>4000) 1,648 / B(1500~4000) 1,723 / C(<=1500) 3,672。
    # 2026-12-18 曾用 1000 作 B/C 边界，导致应用显示 B 2,491 / C 2,904，与报告对不上，已统一为 1500。
    df["ValueSegment"] = pd.cut(
        df["TotalCharges"], bins=[-1, 1500, 4000, 1e9], labels=["C", "B", "A"]
    )
    df["MonthlyBucket"] = pd.cut(
        df["MonthlyCharges"], bins=[0, 35, 70, 100, 1e9], labels=["<35", "35-70", "70-100", "100+"]
    ).astype(str)
    return df, source


@lru_cache(maxsize=1)
def load_model():
    return joblib.load(MODEL_PATH)


@lru_cache(maxsize=1)
def load_meta() -> dict:
    return json.loads(META_PATH.read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def load_metrics() -> dict:
    return json.loads(METRICS_PATH.read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def load_model_comparison() -> pd.DataFrame:
    return pd.read_csv(BASE_DIR / "reports" / "model_comparison.csv")


@lru_cache(maxsize=1)
def load_lift() -> pd.DataFrame:
    return pd.read_csv(BASE_DIR / "reports" / "lift_by_decile.csv")


def score_frame(df: pd.DataFrame) -> pd.DataFrame:
    """给任意客户表打分：新增 ChurnProbability 与 RiskBand。"""
    model, meta = load_model(), load_meta()
    out = df.copy()
    out["ChurnProbability"] = model.predict_proba(out[meta["features"]])[:, 1]
    out["RiskBand"] = pd.cut(
        out["ChurnProbability"],
        bins=[-0.01, meta["threshold"], 0.6, 1.01],
        labels=["低风险", "中风险", "高风险"],
    )
    return out
