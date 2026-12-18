"""数据层测试：原始数据指纹、清洗结果口径、关键业务数字。

这些数字是后面 SQL / BI / 报告 / 应用四处的共同基准，
一旦哪个环节改了清洗逻辑，这里必须第一时间报警。
"""
from __future__ import annotations

import pandas as pd
import pytest

from src.data import load_data

EXPECTED_ROWS = 7043
EXPECTED_CLEAN_COLS = 30
EXPECTED_CHURN = 1869
EXPECTED_MONTHLY_REVENUE = 456116.60
EXPECTED_CHURN_REVENUE = 139130.85


def test_raw_file_fingerprint():
    """原始文件必须与阶段一记录的指纹完全一致（防止数据被静默替换）。"""
    info = load_data.verify_raw()
    assert info["sha256_match"] is True, f"原始数据指纹不符：{info['sha256']}"
    assert info["rows"] == EXPECTED_ROWS
    assert info["cols"] == 21
    assert info["columns_match"] is True


def test_clean_shape_and_schema(clean_df):
    assert clean_df.shape == (EXPECTED_ROWS, EXPECTED_CLEAN_COLS)
    # 关键列必须存在
    for col in ["customerID", "Churn", "ChurnFlag", "tenure", "MonthlyCharges", "TotalCharges"]:
        assert col in clean_df.columns
    assert clean_df["customerID"].is_unique


def test_no_missing_values(clean_df):
    """清洗后不允许还有空值（TotalCharges 的 11 条缺口按 0 填补并留痕）。"""
    assert clean_df.isna().sum().sum() == 0
    assert pd.api.types.is_numeric_dtype(clean_df["TotalCharges"])
    assert pd.api.types.is_numeric_dtype(clean_df["tenure"])


def test_label_consistency(clean_df):
    """Churn 文本与 ChurnFlag 0/1 必须一一对应，不能自相矛盾。"""
    assert set(clean_df["Churn"].unique()) == {"Yes", "No"}
    assert set(clean_df["ChurnFlag"].unique()) == {0, 1}
    mapping = clean_df.groupby("Churn")["ChurnFlag"].agg(["min", "max"])
    assert mapping.loc["Yes", "min"] == mapping.loc["Yes", "max"] == 1
    assert mapping.loc["No", "min"] == mapping.loc["No", "max"] == 0
    assert int(clean_df["ChurnFlag"].sum()) == EXPECTED_CHURN


def test_business_baseline_numbers(clean_df):
    """核心经营数字必须与报告、BI 卡片、应用首页一致。"""
    churn_rate = clean_df["ChurnFlag"].mean()
    assert churn_rate == pytest.approx(0.265369, abs=1e-5)

    mrr = clean_df["MonthlyCharges"].sum()
    assert mrr == pytest.approx(EXPECTED_MONTHLY_REVENUE, abs=0.01)

    churn_mrr = clean_df.loc[clean_df["ChurnFlag"] == 1, "MonthlyCharges"].sum()
    assert churn_mrr == pytest.approx(EXPECTED_CHURN_REVENUE, abs=0.01)

    assert clean_df["MonthlyCharges"].mean() == pytest.approx(64.7617, abs=1e-3)
    assert clean_df["tenure"].median() == 29


def test_value_segments(clean_df):
    """A 层（累计消费 >= 4000）: 1,648 人、14.75% 流失。

    注意两个不同口径，报告里不能混：
    - 累计消费占比（TotalCharges）= 59.95%
    - 当期月费占比（MonthlyCharges）= 34.14%
    """
    seg_a = clean_df[clean_df["TotalCharges"] >= 4000]
    assert len(seg_a) == 1648
    assert seg_a["ChurnFlag"].mean() == pytest.approx(0.147451, abs=1e-5)
    assert seg_a["TotalCharges"].sum() / clean_df["TotalCharges"].sum() == pytest.approx(0.5995, abs=1e-3)
    assert seg_a["MonthlyCharges"].sum() / clean_df["MonthlyCharges"].sum() == pytest.approx(0.3414, abs=1e-3)


def test_contract_risk_gradient(clean_df):
    """业务常识校验：合同越长期，流失率越低（月付 > 一年 > 两年）。"""
    rate = clean_df.groupby("Contract")["ChurnFlag"].mean()
    assert rate["Month-to-month"] == pytest.approx(0.4271, abs=1e-3)
    assert rate["One year"] == pytest.approx(0.1127, abs=1e-3)
    assert rate["Two year"] == pytest.approx(0.0283, abs=1e-3)
    assert rate["Month-to-month"] > rate["One year"] > rate["Two year"]
