"""预算—收益测算：把"该触达多少人"变成一道能算的账。

模型给的是概率，业务要的是"花 30 万、触达 2,000 人，能救回多少钱"。
这里用期望值做情景测算，核心假设只有两条：
  1) 被触达客户的流失概率 = 模型概率（不因触达而变，挽留成功只发生在"本来会走"的人身上）；
  2) 挽留成功率与客户风险无关（行业经验值，可在界面上改）。

边际逻辑：对第 i 个客户，多触达一人的边际收入 = 挽留率 × p_i × 月费_i × 12，
边际成本 = 单次触达成本。边际收入低于成本时再往下打就是亏钱，所以最优触达量
不是"预算能打多少人"，而是"预算内、且边际为正"的那个拐点。
"""
from __future__ import annotations

import numpy as np
import pandas as pd

DEFAULT_COST_PER_CONTACT = 60.0  # 元/人：短信 5 元、外呼 60~120 元，取电话为主的混合打法
DEFAULT_SAVE_RATE = 0.30         # 行业经验值，非承诺


def gain_curve(
    scored: pd.DataFrame,
    cost_per_contact: float = DEFAULT_COST_PER_CONTACT,
    save_rate: float = DEFAULT_SAVE_RATE,
    horizon_months: int = 12,
) -> pd.DataFrame:
    """按概率降序累积，返回"触达前 k 人"的收益曲线。

    列：触达人数 / 累计投入 / 累计期望挽回收入 / 累计净收益 / 累计命中流失 / 累计精度 / 累计覆盖率
    """
    df = scored.sort_values("ChurnProbability", ascending=False)
    prob = df["ChurnProbability"].to_numpy(dtype=float)
    monthly = df["MonthlyCharges"].to_numpy(dtype=float)
    churn = df["ChurnFlag"].to_numpy(dtype=float)

    k = np.arange(1, len(df) + 1)
    cum_rev_at_risk = np.cumsum(prob * monthly * horizon_months)
    cum_saved_rev = cum_rev_at_risk * save_rate
    cum_cost = k * cost_per_contact
    cum_caught = np.cumsum(churn)
    total_churn = churn.sum()

    return pd.DataFrame({
        "触达人数": k,
        "累计投入": cum_cost.round(2),
        "累计期望挽回收入": cum_saved_rev.round(2),
        "累计净收益": (cum_saved_rev - cum_cost).round(2),
        "累计命中流失": cum_caught.astype(int),
        "累计精度": (cum_caught / k).round(4),
        "累计覆盖率": (cum_caught / total_churn).round(4) if total_churn else 0.0,
    })


def _summary_at(curve_row: pd.Series, total_customers: int) -> dict:
    """把曲线的一行翻译成业务话术需要的一组指标。"""
    spent = float(curve_row["累计投入"])
    revenue = float(curve_row["累计期望挽回收入"])
    net = revenue - spent
    return {
        "触达人数": int(curve_row["触达人数"]),
        "占客户比": round(float(curve_row["触达人数"]) / max(total_customers, 1), 4),
        "投入": round(spent, 2),
        "期望挽回收入": round(revenue, 2),
        "净收益": round(net, 2),
        "ROI": round(revenue / spent, 2) if spent > 0 else 0.0,
        "命中流失客户": int(curve_row["累计命中流失"]),
        "命中率": round(float(curve_row["累计精度"]), 4),
        "流失覆盖率": round(float(curve_row["累计覆盖率"]), 4),
    }


def simulate_budget(
    scored: pd.DataFrame,
    budget: float,
    cost_per_contact: float = DEFAULT_COST_PER_CONTACT,
    save_rate: float = DEFAULT_SAVE_RATE,
    horizon_months: int = 12,
) -> dict:
    """给定年度预算，返回建议触达量与收益。

    取 min(预算能覆盖的人数, 边际净收益最大点)：预算花不完是因为再打就亏，
    不是因为没人可打。
    """
    curve = gain_curve(scored, cost_per_contact, save_rate, horizon_months)
    n = len(curve)

    affordable = int(budget // cost_per_contact) if cost_per_contact > 0 else n
    affordable = max(0, min(affordable, n))
    best_idx = int(curve["累计净收益"].to_numpy().argmax()) + 1
    k = min(affordable, best_idx)

    if k == 0:
        return {
            "触达人数": 0, "占客户比": 0.0, "投入": 0.0, "期望挽回收入": 0.0,
            "净收益": 0.0, "ROI": 0.0, "命中流失客户": 0, "命中率": 0.0,
            "流失覆盖率": 0.0, "预算": float(budget), "预算余量": float(budget),
            "受限因素": "预算不足，一人也触达不到",
        }

    row = curve.iloc[k - 1]
    out = _summary_at(row, len(scored))
    out["预算"] = float(budget)
    out["预算余量"] = round(float(budget) - out["投入"], 2)
    if affordable >= best_idx:
        out["受限因素"] = "边际收益已转负，剩余预算打下去是亏的"
    else:
        out["受限因素"] = "预算用尽"
    # 期望挽回人数 = 期望挽回收入 / 客户年化价值均值（近似口径）
    annual_values = scored["MonthlyCharges"] * 12
    out["期望挽回客户数"] = round(
        float(row["累计期望挽回收入"]) / float(annual_values.mean()), 1
    )
    return out


def simulate_threshold(
    scored: pd.DataFrame,
    threshold: float,
    cost_per_contact: float = DEFAULT_COST_PER_CONTACT,
    save_rate: float = DEFAULT_SAVE_RATE,
    horizon_months: int = 12,
) -> dict:
    """给定概率阈值，返回触达量、成本与收益（与模型评估口径对齐）。"""
    curve = gain_curve(scored, cost_per_contact, save_rate, horizon_months)
    k = int((scored["ChurnProbability"] >= threshold).sum())
    if k == 0:
        return {"触达人数": 0, "投入": 0.0, "期望挽回收入": 0.0, "净收益": 0.0,
                "ROI": 0.0, "命中率": 0.0, "流失覆盖率": 0.0, "占客户比": 0.0,
                "命中流失客户": 0, "期望挽回客户数": 0.0}
    row = curve.iloc[k - 1]
    out = _summary_at(row, len(scored))
    annual_values = scored["MonthlyCharges"] * 12
    out["期望挽回客户数"] = round(
        float(row["累计期望挽回收入"]) / float(annual_values.mean()), 1
    )
    return out


def scenario_table(
    scored: pd.DataFrame,
    cost_per_contact: float = DEFAULT_COST_PER_CONTACT,
    save_rate: float = DEFAULT_SAVE_RATE,
    thresholds: tuple[float, ...] = (0.2, 0.3, 0.3692, 0.5, 0.6, 0.7, 0.8),
    horizon_months: int = 12,
) -> pd.DataFrame:
    """不同阈值下的情景对比表，用于让业务自己挑激进度。"""
    rows = []
    for thr in thresholds:
        r = simulate_threshold(scored, thr, cost_per_contact, save_rate, horizon_months)
        rows.append({
            "概率阈值": thr,
            "触达人数": r["触达人数"],
            "占客户比": f"{r['占客户比']:.1%}",
            "命中率": f"{r['命中率']:.1%}",
            "流失覆盖率": f"{r['流失覆盖率']:.1%}",
            "投入(元)": r["投入"],
            "期望挽回(元)": r["期望挽回收入"],
            "净收益(元)": r["净收益"],
            "ROI": r["ROI"],
        })
    return pd.DataFrame(rows)
