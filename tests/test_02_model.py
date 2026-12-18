"""模型层测试：可复现性、指标回归、排序能力、产物完整性。

原则：不重新训练，只验证"落盘的模型 + 落盘的指标 + 落盘的测试集划分"三者自洽。
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from sklearn.metrics import average_precision_score, roc_auc_score

from src.model import features as F

ROOT = Path(__file__).resolve().parents[1]
MODEL_DIR = ROOT / "models"
REPORT_DIR = ROOT / "reports"


@pytest.fixture(scope="session")
def test_frame(clean_df):
    ids = json.loads((MODEL_DIR / "test_ids.json").read_text(encoding="utf-8"))
    ids = set(ids)
    return clean_df[clean_df["customerID"].isin(ids)].reset_index(drop=True)


def test_meta_matches_feature_definition(model_bundle):
    _, meta, _ = model_bundle
    assert meta["features"] == F.FEATURES
    assert meta["model_name"] == "GradientBoosting"
    assert meta["train_size"] + meta["test_size"] == 7043
    assert 0 < meta["threshold"] < 1


def test_predictions_reproduce_metrics(model_bundle, test_frame):
    """用落盘模型对落盘测试集打分，指标必须与 eval_metrics.json 一致。"""
    model, meta, metrics = model_bundle
    assert len(test_frame) == metrics["n_test"] == 1409

    proba = model.predict_proba(test_frame[meta["features"]])[:, 1]
    y = test_frame[F.TARGET].to_numpy()

    assert proba.min() >= 0 and proba.max() <= 1
    assert roc_auc_score(y, proba) == pytest.approx(metrics["roc_auc"], abs=1e-6)
    assert average_precision_score(y, proba) == pytest.approx(metrics["pr_auc"], abs=1e-6)

    pred = (proba >= meta["threshold"]).astype(int)
    tp = int(((pred == 1) & (y == 1)).sum())
    fp = int(((pred == 1) & (y == 0)).sum())
    fn = int(((pred == 0) & (y == 1)).sum())
    assert (tp, fp, fn) == (metrics["tp"], metrics["fp"], metrics["fn"])

    precision = tp / (tp + fp)
    recall = tp / (tp + fn)
    assert precision == pytest.approx(metrics["precision"], abs=1e-6)
    assert recall == pytest.approx(metrics["recall"], abs=1e-6)
    assert metrics["roc_auc"] >= 0.80, "ROC-AUC 低于作品集可接受底线"
    assert metrics["pr_auc"] >= 0.55, "PR-AUC 低于作品集可接受底线"


def test_lift_is_monotonic():
    """十分位提升表必须单调递减，否则说明打分排序不可信。"""
    lift = pd.read_csv(REPORT_DIR / "lift_by_decile.csv")
    assert len(lift) == 10
    lift = lift.assign(_d=lift["十分位"].str.extract(r"(\d+)").astype(int)).sort_values("_d")
    rates = lift["流失率"].tolist()
    assert rates == sorted(rates, reverse=True)
    assert rates[0] == pytest.approx(0.7730, abs=5e-3)
    assert rates[0] / rates[3] > 2.0, "D1 相比 D4 应有 2 倍以上提升"
    assert lift["累计捕获率"].iloc[0] == pytest.approx(0.2914, abs=5e-3)


def test_feature_importance_top5():
    """SHAP 归因的前五项必须与报告口径一致。"""
    imp = pd.read_csv(REPORT_DIR / "feature_importance.csv")
    top5 = imp.head(5)["特征"].tolist()
    expected = {
        "Contract_Month-to-month",
        "tenure",
        "OnlineSecurity_No",
        "InternetService_Fiber optic",
        "TechSupport_No",
    }
    assert set(top5) == expected, f"实际 Top5：{top5}"
    assert imp["平均绝对SHAP"].is_monotonic_decreasing


def test_risk_list_file():
    """Top200 风险名单：行数、去重、按概率降序。"""
    df = pd.read_csv(REPORT_DIR / "top200_risk_customers.csv")
    assert len(df) == 200
    assert df["customerID"].is_unique
    assert df["ChurnProbability"].is_monotonic_decreasing
    assert df["ChurnProbability"].between(0, 1).all()


def test_scoring_handles_single_row(model_bundle, clean_df):
    """线上单条打分不能崩：取一行，概率应落在 (0,1)。"""
    model, meta, _ = model_bundle
    one = clean_df.head(1)[meta["features"]]
    p = model.predict_proba(one)[0, 1]
    assert 0 < float(p) < 1
    assert not np.isnan(p)
