"""生成报告用的预算—收益曲线图（图 18）。

为什么单独画：正文的 ROI 表只给离散情景，曲线才能看出「边际收益转负」的拐点在哪。
数据口径与 Streamlit 业务建议页完全一致（src/app/roi.py），避免报告与系统两套数。

运行：python -m src.report.roi_figure
"""
from __future__ import annotations

import matplotlib.pyplot as plt

from src.analysis.style import COLOR_ACCENT, COLOR_CHURN, COLOR_STAY, set_style
from src.app.data import load_customers, score_frame
from src.app.roi import DEFAULT_COST_PER_CONTACT, DEFAULT_SAVE_RATE, gain_curve
from src.data.load_data import BASE_DIR

FIG = BASE_DIR / "reports" / "figures"


def build(cost: float = DEFAULT_COST_PER_CONTACT, save_rate: float = DEFAULT_SAVE_RATE,
          budget: float = 300_000.0) -> "object":
    set_style()
    df, _ = load_customers()
    scored = score_frame(df)
    curve = gain_curve(scored, cost_per_contact=cost, save_rate=save_rate)

    k = curve["触达人数"].to_numpy()
    rev = curve["累计期望挽回收入"].to_numpy() / 1e4
    spend = curve["累计投入"].to_numpy() / 1e4
    net = curve["累计净收益"].to_numpy() / 1e4
    best = int(curve["累计净收益"].to_numpy().argmax()) + 1
    afford = min(int(budget // cost), len(curve))
    pick = min(afford, best)

    fig, ax = plt.subplots(figsize=(9.2, 4.4))
    ax.plot(k, rev, color=COLOR_STAY, lw=2, label="累计期望挽回收入")
    ax.plot(k, spend, color=COLOR_CHURN, lw=2, ls="--", label="累计投入")
    ax.plot(k, net, color=COLOR_ACCENT, lw=2.4, label="累计净收益")
    ax.axvline(pick, color="#8899AA", lw=1, ls=":")
    ax.annotate(f"建议触达 {pick:,} 人\n净收益 {net[pick - 1]:.1f} 万元",
                xy=(pick, net[pick - 1]), xytext=(pick + len(k) * 0.10, net[pick - 1] * 0.42),
                fontsize=9, color="#33475B",
                arrowprops=dict(arrowstyle="->", color="#8899AA", lw=0.9,
                                connectionstyle="arc3,rad=-0.2"))
    ax.set_xlabel("按风险从高到低触达的客户数")
    ax.set_ylabel("万元")
    ax.set_title(f"预算—收益曲线（单次触达 {cost:.0f} 元，挽留成功率 {save_rate:.0%}）")
    ax.set_xlim(0, len(k))
    ax.legend(loc="upper left")
    ax.grid(alpha=0.35)

    FIG.mkdir(parents=True, exist_ok=True)
    out = FIG / "18_roi_gain_curve.png"
    fig.tight_layout()
    fig.savefig(out)
    plt.close(fig)
    return out


if __name__ == "__main__":
    p = build()
    print(f"[OK] 已生成：{p}（{p.stat().st_size / 1024:.0f} KB）")
