"""SHAP 归因测试：口径、可加性、稳定性、方向、导出联动。

这组用例守的是「解释必须和预测同源」这件事：
- 可加性（base + ΣSHAP = decision_function）错了，说明 SHAP 值不是这个模型算出来的；
- 稳定性（同一行单独算 vs 混批算）错了，说明背景在漂，名单里的主因会变；
- 方向（月付 >0、两年合约 <0、光纤 >0）错了，说明聚合口径写反了，业务会照着错的话术外呼。
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from src.app import explain
from src.app.data import load_meta, score_frame
from src.app.exports import build_csv, build_risk_frame, build_workbook
from src.model.features import CATEGORICAL_FEATURES, FEATURES


@pytest.fixture(scope="module")
def sample(clean_df):
    return clean_df.head(400).reset_index(drop=True)


def test_additivity_matches_decision_function(model_bundle, sample):
    model, _, _ = model_bundle
    res = explain.additivity_check(model, sample.head(300))
    assert res["within_tolerance"], res
    assert res["max_abs_error"] < 1e-6


def test_explanation_is_batch_invariant(model_bundle, sample):
    """同一个客户，单独算和混在一批里算，结果必须一致（背景固定）。"""
    model, _, _ = model_bundle
    res = explain.stability_check(model, sample.head(1), sample.iloc[50:350])
    assert res["stable"], res


def test_grouped_shap_has_one_row_per_customer(model_bundle, sample):
    model, _, _ = model_bundle
    g, base = explain.group_matrix(model, sample.head(50))
    assert g.shape[0] == 50
    assert set(g.columns) == set(FEATURES)
    assert not g.isna().any().any()
    assert isinstance(base, float)


def test_business_direction_is_sane(model_bundle, sample):
    """方向抽检：月付推高、两年合约拉低、光纤推高、电子支票推高。"""
    model, _, _ = model_bundle
    g, _ = explain.group_matrix(model, sample)
    df = sample

    mtm = df["Contract"].values == "Month-to-month"
    two = df["Contract"].values == "Two year"
    assert g.loc[mtm, "Contract"].mean() > 0
    assert g.loc[two, "Contract"].mean() < 0

    fiber = df["InternetService"].values == "Fiber optic"
    assert g.loc[fiber, "InternetService"].mean() > 0

    echeck = df["PaymentMethod"].values == "Electronic check"
    assert g.loc[echeck, "PaymentMethod"].mean() > 0

    # 新客风险更高：tenure 的 SHAP 在新客里偏正
    newbie = df["tenure"].values <= 6
    if newbie.sum() > 5:
        assert g.loc[newbie, "tenure"].mean() > 0


def test_reasons_are_human_readable_and_ordered(model_bundle, sample):
    model, _, _ = model_bundle
    rows = explain.reasons_for_frame(model, sample.head(20), k=3)
    assert len(rows) == 20
    for text in rows:
        assert text and "（" in text and "）" in text
        assert text.count("；") == 2  # 恰好 3 条
        assert ("推高" in text) or ("拉低" in text)

    detail = explain.local_table(model, sample.head(1), raw=sample.head(1), top_k=5)
    assert len(detail) == 5
    # 必须是按 |SHAP| 降序
    mags = detail["SHAP"].abs().tolist()
    assert mags == sorted(mags, reverse=True)


def test_reasons_keep_row_order(model_bundle, sample):
    model, _, _ = model_bundle
    sub = sample.head(30).copy()
    scored = score_frame(sub)
    out = explain.add_reasons(model, sub, scored, k=3)
    assert len(out) == len(scored)
    assert out["主因"].notna().all()
    # 同一行单独算一次，应与批量结果字面一致
    one = explain.reasons_for_frame(model, sub.iloc[[7]], k=3)[0]
    assert out["主因"].iloc[7] == one


def test_risk_frame_carries_reasons(model_bundle, sample):
    model, _, _ = model_bundle
    scored = explain.add_reasons(model, sample, score_frame(sample), k=3)
    risk = build_risk_frame(scored)
    assert "主因" in risk.columns
    assert risk["主因"].str.len().gt(0).all()
    # 主因列必须跟着概率一起降序，不能错行
    top = risk.iloc[0]
    assert top["ChurnProbability"] == risk["ChurnProbability"].max()

    csv = build_csv(scored)
    assert "主因" in csv.decode("utf-8-sig").splitlines()[0]


def test_workbook_has_reason_column(model_bundle, sample):
    from io import BytesIO

    import openpyxl

    model, _, _ = model_bundle
    meta = load_meta()
    scored = explain.add_reasons(model, sample.head(60), score_frame(sample.head(60)), k=3)
    data = build_workbook(scored, meta)
    wb = openpyxl.load_workbook(BytesIO(data))
    ws = wb["风险名单"]
    head = [c.value for c in ws[1]]
    assert "主因" in head
    col = head.index("主因") + 1
    assert ws.cell(row=2, column=col).value
    assert "推高" in ws.cell(row=2, column=col).value or "拉低" in ws.cell(row=2, column=col).value
