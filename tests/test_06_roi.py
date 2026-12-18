"""预算—收益测算测试：钱的口径不能算错，边界不能崩。"""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from src.app.data import load_meta, score_frame
from src.app.exports import build_workbook
from src.app.roi import (
    DEFAULT_COST_PER_CONTACT,
    gain_curve,
    scenario_table,
    simulate_budget,
    simulate_threshold,
)


@pytest.fixture(scope="module")
def scored(clean_df):
    return score_frame(clean_df)


@pytest.fixture(scope="module")
def meta():
    return load_meta()


def test_curve_is_monotone_and_capped(scored):
    curve = gain_curve(scored, cost_per_contact=12.0, save_rate=0.30)
    assert len(curve) == len(scored)
    assert curve["触达人数"].iloc[-1] == len(scored)
    assert curve["累计投入"].is_monotonic_increasing
    assert curve["累计期望挽回收入"].is_monotonic_increasing
    assert curve["累计命中流失"].is_monotonic_increasing
    # 全量触达时命中率必须等于整体流失率
    assert curve["累计精度"].iloc[-1] == pytest.approx(0.265369, abs=1e-4)


def test_expected_value_math(scored):
    """前 k 人的期望挽回收入 = 挽留率 × Σ(概率×月费×12)，手算校验。"""
    k, rate, cost = 200, 0.30, 12.0
    curve = gain_curve(scored, cost, rate)
    top = scored.sort_values("ChurnProbability", ascending=False).head(k)
    manual = rate * float((top["ChurnProbability"] * top["MonthlyCharges"] * 12).sum())
    assert curve["累计期望挽回收入"].iloc[k - 1] == pytest.approx(manual, rel=1e-6)
    assert curve["累计投入"].iloc[k - 1] == pytest.approx(k * cost, rel=1e-6)


def test_budget_respects_constraint(scored):
    budget, cost = 30_000.0, 60.0
    plan = simulate_budget(scored, budget, cost, 0.30)
    assert plan["触达人数"] > 0
    assert plan["投入"] <= budget + 1e-6, "投入不得超过预算"
    assert plan["触达人数"] <= int(budget // cost)
    assert plan["预算余量"] >= -1e-6
    # 边际为正才会进名单：最后一个人的边际收入不该是负的
    assert plan["净收益"] > 0


def test_zero_and_expensive_budget_edges(scored):
    assert simulate_budget(scored, 0, 12.0)["触达人数"] == 0
    assert simulate_budget(scored, 50, 12.0)["触达人数"] == 4
    # 触达成本高到离谱时，最优解是少打甚至不打
    plan = simulate_budget(scored, 10_000_000, 5000.0, 0.05)
    assert plan["触达人数"] <= len(scored)
    assert plan["受限因素"] in {"预算用尽", "边际收益已转负，剩余预算打下去是亏的"}


def test_threshold_consistency_with_model(scored):
    thr = 0.3692
    r = simulate_threshold(scored, thr, DEFAULT_COST_PER_CONTACT, 0.30)
    assert r["触达人数"] == int((scored["ChurnProbability"] >= thr).sum())
    assert 0.6 < r["命中率"] < 0.65       # 该阈值下精确率约 0.62
    assert 0.70 < r["流失覆盖率"] < 0.73  # 召回约 0.715
    table = scenario_table(scored)
    assert len(table) == 7
    assert table["触达人数"].is_monotonic_decreasing


def test_workbook_carries_budget_sheet(scored, meta):
    from io import BytesIO

    from openpyxl import load_workbook

    data = build_workbook(scored, meta, budget=300_000, cost_per_contact=12.0, save_rate=0.30)
    wb = load_workbook(BytesIO(data))
    assert wb.sheetnames == ["风险名单", "分层汇总", "预算测算", "口径说明"]
    ws = wb["预算测算"]
    text = " ".join(str(c.value) for row in ws.iter_rows() for c in row if c.value)
    assert "建议触达人数" in text
    assert "300,000" in text
    # 不传预算时不写这张表，避免凭空造数
    assert load_workbook(BytesIO(build_workbook(scored, meta))).sheetnames == [
        "风险名单", "分层汇总", "口径说明"
    ]
