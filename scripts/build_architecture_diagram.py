"""生成项目架构图（阶段十交付物）：reports/figures/00_architecture.png

一条横向的五段流水线：数据源 → 数据处理 → 数仓与分析 → 建模 → 应用交付。
每个节点下方标注该环节的真实产物与关键数字，便于面试时直接指着讲。
"""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

BASE_DIR = Path(__file__).resolve().parents[1]
OUT = BASE_DIR / "reports" / "figures" / "00_architecture.png"

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False

STAGES = [
    {
        "title": "① 数据源",
        "color": "#E8F0FE",
        "edge": "#3B6FD4",
        "lines": [
            "IBM Telco Customer Churn",
            "7,043 行 × 21 列",
            "SHA-256 指纹校验",
            "只读，永不覆盖",
        ],
    },
    {
        "title": "② 数据加工",
        "color": "#E9F6EC",
        "edge": "#2E8B57",
        "lines": [
            "清洗宽表 7,043×30",
            "11 条空值按 0 填补留痕",
            "EDA 11 图 + 建模 6 图",
            "K-Means 4 群分群",
        ],
    },
    {
        "title": "③ 数仓与分析",
        "color": "#FFF4E5",
        "edge": "#D98324",
        "lines": [
            "MySQL 8.0 · 4 张业务表",
            "v_customer_360 宽视图",
            "BI 星型层 fact+4 dim",
            "24 条 SQL 分析全部落盘",
        ],
    },
    {
        "title": "④ 建模预测",
        "color": "#F3EAFB",
        "edge": "#7B4FA8",
        "lines": [
            "8 组配置 × 5 折 CV 选型",
            "GradientBoosting + 阈值 0.369",
            "ROC 0.843 / PR 0.660",
            "SHAP 归因 + Top200 名单",
        ],
    },
    {
        "title": "⑤ 应用交付",
        "color": "#FDECEF",
        "edge": "#C0392B",
        "lines": [
            "Streamlit 7 页交互系统",
            "Power BI 4 页看板",
            "PDF 分析报告 10 页",
            "pytest 46 条断言全绿",
        ],
    },
]


def main() -> Path:
    fig, ax = plt.subplots(figsize=(16, 6.2), dpi=200)
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.axis("off")

    ax.text(
        50, 95, "客户流失分析及预测系统 · 端到端架构",
        ha="center", va="center", fontsize=22, fontweight="bold", color="#1A1A1A",
    )
    ax.text(
        50, 88.5, "Python 3.11 · MySQL 8.0 · scikit-learn · Streamlit · Power BI",
        ha="center", va="center", fontsize=11.5, color="#555555",
    )

    n = len(STAGES)
    box_w, box_h = 16.6, 40
    gap = (100 - n * box_w) / (n + 1)
    y0 = 34

    for i, st in enumerate(STAGES):
        x = gap + i * (box_w + gap)
        shadow = FancyBboxPatch(
            (x + 0.6, y0 - 0.6), box_w, box_h,
            boxstyle="round,pad=0.4,rounding_size=1.6",
            linewidth=0, facecolor="#00000010", zorder=1,
        )
        ax.add_patch(shadow)
        box = FancyBboxPatch(
            (x, y0), box_w, box_h,
            boxstyle="round,pad=0.4,rounding_size=1.6",
            linewidth=2, edgecolor=st["edge"], facecolor=st["color"], zorder=2,
        )
        ax.add_patch(box)

        # 标题条
        header = FancyBboxPatch(
            (x, y0 + box_h - 8), box_w, 8,
            boxstyle="round,pad=0.4,rounding_size=1.6",
            linewidth=0, facecolor=st["edge"], alpha=0.92, zorder=3,
        )
        ax.add_patch(header)
        ax.text(
            x + box_w / 2, y0 + box_h - 4.2, st["title"],
            ha="center", va="center", fontsize=13.5, fontweight="bold", color="white", zorder=4,
        )

        for j, line in enumerate(st["lines"]):
            ax.text(
                x + 1.6, y0 + box_h - 14 - j * 6.6, "· " + line,
                ha="left", va="center", fontsize=10.2, color="#22313F", zorder=4,
            )

        if i < n - 1:
            ax.add_patch(FancyArrowPatch(
                (x + box_w + 0.5, y0 + box_h / 2),
                (x + box_w + gap - 0.5, y0 + box_h / 2),
                arrowstyle="-|>", mutation_scale=22, linewidth=2.2,
                color="#8A8A8A", zorder=2,
            ))

    # 底部：贯穿全程的工程约束
    bar = mpatches.FancyBboxPatch(
        (gap, 12), 100 - 2 * gap, 13,
        boxstyle="round,pad=0.4,rounding_size=1.2",
        linewidth=1.2, edgecolor="#BFC9D4", facecolor="#F5F7FA", zorder=2,
    )
    ax.add_patch(bar)
    ax.text(
        50, 20.5,
        "贯穿全程的工程约束：原始数据只读 + 全流程 SHA-256 留痕 ｜ 预处理只在训练折内拟合（无泄漏） ｜ 测试集只评估一次 ｜ 每个数字都能回溯到 SQL 或 CSV",
        ha="center", va="center", fontsize=10.5, color="#34495E",
    )
    ax.text(
        50, 15.8,
        "版本管理 Git（10+ 次阶段提交） ｜ 自动化测试 46 条 ｜ 交付物：脚本可复现，不依赖手工步骤",
        ha="center", va="center", fontsize=10.5, color="#34495E",
    )

    fig.tight_layout()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return OUT


if __name__ == "__main__":
    p = main()
    print(f"saved: {p} ({p.stat().st_size} bytes)")
