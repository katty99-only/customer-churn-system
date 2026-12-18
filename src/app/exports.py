"""可交付给运营的名单导出。

为什么单独一层：分析结论要能被"拿走执行"，所以名单必须带
优先级、金额、动作建议和口径说明，而不是甩一个 CSV 让业务自己猜。
输出格式为 xlsx（三个工作表）+ csv（仅名单，便于导入外呼系统）。
"""
from __future__ import annotations

from io import BytesIO

import pandas as pd
from openpyxl.utils import get_column_letter

LIST_COLUMNS = [
    "优先级", "customerID", "ChurnProbability", "RiskBand", "主因", "tenure",
    "Contract", "InternetService", "PaymentMethod", "MonthlyCharges",
    "年化价值", "期望年损失", "建议动作",
]

ACTIONS = {
    "高风险": "24h 内电话外呼 + 主管二次跟进；推折扣换两年合约；光纤用户同步排查网络质量",
    "中风险": "本周触达名单：短信 + 优惠券；引导签一年合约；关注账单异常与投诉",
    "低风险": "常规维护，不主动打扰；可做升级销售",
}


def build_risk_frame(scored: pd.DataFrame) -> pd.DataFrame:
    """按流失概率降序整理名单，补优先级、金额与动作。

    若传进来的表里有「主因」（由 src.app.explain 生成），一并带出——
    外呼时第一句话就有依据，而不是只给一个概率。
    """
    df = scored.sort_values("ChurnProbability", ascending=False).copy()
    df["优先级"] = range(1, len(df) + 1)
    df["年化价值"] = (df["MonthlyCharges"] * 12).round(2)
    df["期望年损失"] = (df["ChurnProbability"] * df["MonthlyCharges"] * 12).round(2)
    df["建议动作"] = df["RiskBand"].astype(str).map(ACTIONS).fillna(ACTIONS["低风险"])
    df["ChurnProbability"] = df["ChurnProbability"].round(4)
    if "主因" not in df.columns:
        df["主因"] = ""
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
        ("价值分层口径",
         "A/B/C 按累计消费 TotalCharges 切：A>4000、B 1500~4000、C≤1500（与报告一致）；"
         "与本表「年化价值」（当月月费×12）是两个不同口径，不要混用"),
        ("期望年损失", "流失概率 × 月费 × 12，用于排序预算投放（比单看概率更贴近钱）"),
        ("高风险人数", f"{high:,} 人"),
        ("免责", "概率是历史特征下的风险估计，不是客户真实离职意愿；挽留收益需 A/B 实验验证"),
    ]
    return pd.DataFrame(rows, columns=["项目", "说明"])


def build_workbook(
    scored: pd.DataFrame,
    meta: dict,
    budget: float | None = None,
    cost_per_contact: float | None = None,
    save_rate: float | None = None,
) -> bytes:
    """生成可直接发给运营的 xlsx（名单 / 分层汇总 / 预算测算 / 口径说明）。

    传了 budget 才写「预算测算」表，避免没给成本假设时凭空造数。
    """
    thr = float(meta.get("threshold", 0.3692))
    risk = build_risk_frame(scored)
    summary = build_summary(scored)
    notes = _notes(meta, len(scored), int((scored["RiskBand"] == "高风险").sum()), thr)

    sheets = [("风险名单", risk), ("分层汇总", summary)]
    if budget is not None:
        from src.app.roi import DEFAULT_COST_PER_CONTACT, DEFAULT_SAVE_RATE
        from src.app.roi import scenario_table, simulate_budget

        cost = DEFAULT_COST_PER_CONTACT if cost_per_contact is None else cost_per_contact
        rate = DEFAULT_SAVE_RATE if save_rate is None else save_rate
        plan = simulate_budget(scored, budget, cost, rate)
        head = pd.DataFrame([
            ("年度预算", f"{budget:,.0f} 元"),
            ("单次触达成本", f"{cost:,.2f} 元/人"),
            ("挽留成功率假设", f"{rate:.0%}"),
            ("建议触达人数", f"{plan['触达人数']:,} 人（占客户 {plan['占客户比']:.1%}）"),
            ("预计投入", f"{plan['投入']:,.0f} 元"),
            ("预计挽回年收入", f"{plan['期望挽回收入']:,.0f} 元（约 {plan['期望挽回客户数']:.0f} 个客户）"),
            ("净收益", f"{plan['净收益']:,.0f} 元，ROI {plan['ROI']:.1f}x"),
            ("名单命中率", f"{plan['命中率']:.1%}，覆盖 {plan['流失覆盖率']:.1%} 的流失客户"),
            ("受限因素", str(plan["受限因素"])),
            ("口径", "期望值测算，非承诺；挽留成功率需 A/B 实验验证"),
        ], columns=["项目", "说明"])
        sheets.append(("预算测算", head))
    sheets.append(("口径说明", notes))

    buf = BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        for name, frame in sheets:
            frame.to_excel(writer, sheet_name=name, index=False)
        for name in ("风险名单", "分层汇总", "预算测算", "口径说明"):
            if name not in writer.sheets:
                continue
            ws = writer.sheets[name]
            # 名单列较多，按列名给宽度，避免「主因」被挤成一列字
            widths = {"优先级": 8, "customerID": 20, "ChurnProbability": 14, "RiskBand": 10,
                      "主因": 72, "tenure": 8, "Contract": 18, "InternetService": 14,
                      "PaymentMethod": 24, "MonthlyCharges": 14, "年化价值": 12,
                      "期望年损失": 14, "建议动作": 46, "项目": 22, "说明": 90}
            for c_idx, cell in enumerate(ws[1], start=1):
                head = cell.value
                if head in widths:
                    ws.column_dimensions[get_column_letter(c_idx)].width = widths[head]
            ws.freeze_panes = "A2"
    return buf.getvalue()


def build_csv(scored: pd.DataFrame) -> bytes:
    """仅名单的 CSV（utf-8-sig，Excel 直接双击不乱码）。"""
    return build_risk_frame(scored).to_csv(index=False).encode("utf-8-sig")
