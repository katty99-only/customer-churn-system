"""可交付给运营的名单导出。

为什么单独一层：分析结论要能被"拿走执行"，所以名单必须带
优先级、金额、动作建议和口径说明，而不是甩一个 CSV 让业务自己猜。
输出格式为 xlsx（三个工作表）+ csv（仅名单，便于导入外呼系统）。
"""
from __future__ import annotations

from io import BytesIO

import pandas as pd

LIST_COLUMNS = [
    "优先级", "customerID", "ChurnProbability", "RiskBand", "tenure",
    "Contract", "InternetService", "PaymentMethod", "MonthlyCharges",
    "年化价值", "期望年损失", "建议动作",
]

ACTIONS = {
    "高风险": "24h 内电话外呼 + 主管二次跟进；推折扣换两年合约；光纤用户同步排查网络质量",
    "中风险": "本周触达名单：短信 + 优惠券；引导签一年合约；关注账单异常与投诉",
    "低风险": "常规维护，不主动打扰；可做升级销售",
}


def build_risk_frame(scored: pd.DataFrame) -> pd.DataFrame:
    """按流失概率降序整理名单，补优先级、金额与动作。"""
    df = scored.sort_values("ChurnProbability", ascending=False).copy()
    df["优先级"] = range(1, len(df) + 1)
    df["年化价值"] = (df["MonthlyCharges"] * 12).round(2)
    df["期望年损失"] = (df["ChurnProbability"] * df["MonthlyCharges"] * 12).round(2)
    df["建议动作"] = df["RiskBand"].astype(str).map(ACTIONS).fillna(ACTIONS["低风险"])
    df["ChurnProbability"] = df["ChurnProbability"].round(4)
    return df[LIST_COLUMNS]


def build_summary(scored: pd.DataFrame) -> pd.DataFrame:
    """分层汇总：人数、占比、实际流失率、月费池、期望年损失。"""
    df = scored.copy()
    df["期望年损失"] = df["ChurnProbability"] * df["MonthlyCharges"] * 12
    out = (df.groupby("RiskBand", observed=True)
             .agg(客户数=("customerID", "size"),
                  实际流失率=("ChurnFlag", "mean"),
                  月费合计=("MonthlyCharges", "sum"),
                  期望年损失=("期望年损失", "sum"))
             .reset_index())
    out["客户占比"] = out["客户数"] / len(df)
    out = out.sort_values("客户数", ascending=False)
    return out.round(4)


def _notes(meta: dict, total: int, high: int, thr: float) -> pd.DataFrame:
    rows = [
        ("数据口径", f"共 {total:,} 个客户，来自 churn_analytics.v_customer_360（离线快照）"),
        ("模型", f"{meta.get('model_name', 'GradientBoosting')}，交叉验证选型，测试集只评估一次"),
        ("判定阈值", f"{thr:.4f}（训练集 OOF 上 F1 最优点，非 0.5）"),
        ("风险分档", "高风险 = 概率 ≥ 0.60；中风险 = 阈值 ~ 0.60；低风险 = < 阈值"),
        ("优先级", "按流失概率降序编号，1 为最该先打"),
        ("年化价值", "月费 × 12，用于估算单个客户值多少钱"),
        ("期望年损失", "流失概率 × 月费 × 12，用于排序预算投放（比单看概率更贴近钱）"),
        ("高风险人数", f"{high:,} 人"),
        ("免责", "概率是历史特征下的风险估计，不是客户真实离职意愿；挽留收益需 A/B 实验验证"),
    ]
    return pd.DataFrame(rows, columns=["项目", "说明"])


def build_workbook(scored: pd.DataFrame, meta: dict) -> bytes:
    """生成可直接发给运营的 xlsx（名单 / 分层汇总 / 口径说明）。"""
    thr = float(meta.get("threshold", 0.3692))
    risk = build_risk_frame(scored)
    summary = build_summary(scored)
    notes = _notes(meta, len(scored), int((scored["RiskBand"] == "高风险").sum()), thr)

    buf = BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        risk.to_excel(writer, sheet_name="风险名单", index=False)
        summary.to_excel(writer, sheet_name="分层汇总", index=False)
        notes.to_excel(writer, sheet_name="口径说明", index=False)
        for name, width in (("风险名单", 96), ("分层汇总", 60), ("口径说明", 90)):
            ws = writer.sheets[name]
            ws.column_dimensions["A"].width = 10
            ws.column_dimensions["B"].width = 22
            ws.column_dimensions["C"].width = 16
            ws.column_dimensions["D"].width = 22
            ws.column_dimensions["E"].width = 18
            ws.column_dimensions["F"].width = 22
            ws.column_dimensions["G"].width = 60
            ws.freeze_panes = "A2"
    return buf.getvalue()


def build_csv(scored: pd.DataFrame) -> bytes:
    """仅名单的 CSV（utf-8-sig，Excel 直接双击不乱码）。"""
    return build_risk_frame(scored).to_csv(index=False).encode("utf-8-sig")
