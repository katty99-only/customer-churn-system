"""统一绘图风格（中文字体、配色、尺寸）。"""
from __future__ import annotations

import matplotlib
import matplotlib.pyplot as plt

# 业务语义配色：流失=红，留存=蓝灰
COLOR_CHURN = "#D64545"
COLOR_STAY = "#4C6E91"
COLOR_ACCENT = "#E8A33D"
PALETTE = ["#4C6E91", "#D64545", "#E8A33D", "#5B8C5A", "#7D6B91", "#3E7C8C"]


def set_style() -> None:
    matplotlib.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "DejaVu Sans"]
    matplotlib.rcParams["axes.unicode_minus"] = False
    matplotlib.rcParams.update({
        "figure.dpi": 110,
        "savefig.dpi": 150,
        "savefig.bbox": "tight",
        "figure.facecolor": "white",
        "axes.facecolor": "white",
        "axes.edgecolor": "#CCCCCC",
        "axes.grid": True,
        "grid.color": "#EEEEEE",
        "grid.linewidth": 0.8,
        "axes.axisbelow": True,
        "axes.titlesize": 14,
        "axes.titleweight": "bold",
        "axes.labelsize": 11,
        "xtick.labelsize": 10,
        "ytick.labelsize": 10,
        "legend.frameon": False,
        "axes.spines.top": False,
        "axes.spines.right": False,
    })


def annotate_bars(ax, fmt="{:.1f}%", vertical: bool = True) -> None:
    """在柱状图上标注数值。

    vertical=True 用于 ax.bar（竖柱，标注高度）；False 用于 ax.barh（横柱，标注宽度）。
    早期版本默认取 width，导致竖柱全部标成柱宽 0.8——已修正。
    """
    for p in ax.patches:
        if vertical:
            x = p.get_x() + p.get_width() / 2
            y = p.get_height()
            ax.annotate(fmt.format(y), (x, y), ha="center", va="bottom", fontsize=9,
                        xytext=(0, 3), textcoords="offset points")
        else:
            x = p.get_width()
            y = p.get_y() + p.get_height() / 2
            ax.annotate(fmt.format(x), (x, y), ha="left", va="center", fontsize=9,
                        xytext=(3, 0), textcoords="offset points")
