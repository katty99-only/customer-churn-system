"""名单导出测试：交给运营的东西必须能被打开、口径自洽。"""
from __future__ import annotations

from io import BytesIO

import pandas as pd
import pytest
from openpyxl import load_workbook

from src.app.data import load_meta, score_frame
from src.app.exports import build_csv, build_risk_frame, build_summary, build_workbook


@pytest.fixture(scope="module")
def scored(clean_df):
    return score_frame(clean_df)


@pytest.fixture(scope="module")
def meta():
    return load_meta()


def test_risk_frame_sorted_and_complete(scored):
    df = build_risk_frame(scored)
    assert len(df) == len(scored) == 7043
    assert df["优先级"].tolist() == list(range(1, len(df) + 1))
    assert df["ChurnProbability"].is_monotonic_decreasing
    assert df["customerID"].is_unique
    assert df["年化价值"].iloc[0] == pytest.approx(df["MonthlyCharges"].iloc[0] * 12, abs=0.01)
    assert set(df["建议动作"]).issubset({
        "24h 内电话外呼 + 主管二次跟进；推折扣换两年合约；光纤用户同步排查网络质量",
        "本周触达名单：短信 + 优惠券；引导签一年合约；关注账单异常与投诉",
        "常规维护，不主动打扰；可做升级销售",
    })


def test_summary_totals_match(scored):
    s = build_summary(scored)
    assert s["客户数"].sum() == len(scored)
    assert s["客户占比"].sum() == pytest.approx(1.0, abs=1e-6)
    # 高风险档的实际流失率应显著高于整体，否则分档没意义
    high = s.loc[s["RiskBand"].astype(str) == "高风险", "实际流失率"].iloc[0]
    assert high > scored["ChurnFlag"].mean() * 2


def test_workbook_has_three_sheets(scored, meta):
    data = build_workbook(scored, meta)
    assert len(data) > 100_000, "工作簿过小，可能没写进内容"
    wb = load_workbook(BytesIO(data))
    assert wb.sheetnames == ["风险名单", "分层汇总", "口径说明"]
    ws = wb["风险名单"]
    assert ws.max_row == len(scored) + 1  # 含表头
    assert ws.freeze_panes == "A2"
    assert wb["口径说明"].max_row >= 8
    # 口径说明是给业务方直接看的纯文本，混进 markdown/HTML 标签会原样显示出来
    for row in wb["口径说明"].iter_rows(values_only=True):
        for cell in row:
            assert "<b>" not in str(cell) and "</b>" not in str(cell), \
                f"口径说明带标签：{cell}"


def test_csv_is_excel_friendly(scored):
    raw = build_csv(scored)
    text = raw.decode("utf-8-sig")  # 必须能按 utf-8-sig 解码（Excel 双击不乱码）
    first = text.splitlines()[0]
    for col in ["优先级", "customerID", "ChurnProbability", "建议动作"]:
        assert col in first
    df = pd.read_csv(BytesIO(raw))
    assert len(df) == len(scored)
