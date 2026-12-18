"""Streamlit 应用主入口。

启动：
    streamlit run src/app/app.py
或（推荐，脚本已封装环境变量与端口）：
    powershell -File scripts/start_app.ps1
"""
from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

# 允许 `streamlit run src/app/app.py` 时以项目根为导入根
ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.app import ui, views  # noqa: E402

PAGES = {
    "项目介绍": views.page_intro,
    "数据概览": views.page_overview,
    "流失分析": views.page_churn_analysis,
    "客户分群": views.page_segments,
    "流失预测": views.page_predict,
    "模型评估": views.page_evaluate,
    "业务建议": views.page_advice,
}

PAGE_META = {
    "项目介绍": ("概览", "项目背景、数据链路与三个核心结论"),
    "数据概览": ("总览", "客户规模、收入池与结构分布"),
    "流失分析": ("诊断", "按维度拆流失率，定位高风险客群"),
    "客户分群": ("分层", "价值 × 生命周期，判断先守谁"),
    "流失预测": ("预测", "单客打分与批量名单生成"),
    "模型评估": ("评估", "选型依据、指标与可解释性"),
    "业务建议": ("行动", "分层动作、预算测算与名单导出"),
}


def _footer() -> None:
    choice = st.session_state.get("_page_choice", "")
    tilt = PAGE_META.get(choice, ("", ""))[0]
    ui.footer(
        "客户流失分析及预测系统 · 数据源 IBM Telco Customer Churn（教学数据集，非真实运营商数据）",
        f"{tilt} · Streamlit + scikit-learn + MySQL 8.0",
    )


def main() -> None:
    st.set_page_config(
        page_title="客户流失分析及预测系统",
        page_icon="📉",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    ui.inject_theme()

    ui.sidebar_brand("客户流失分析及预测系统", "IBM Telco · 7,043 客户 · 21 字段")
    ui.sidebar_label("导航")
    choice = st.sidebar.radio("导航", list(PAGES), label_visibility="collapsed")
    st.session_state["_page_choice"] = choice

    st.sidebar.divider()
    st.sidebar.markdown(
        '<div class="sb-label">技术栈</div>'
        '<div style="font-size:.8rem;line-height:1.85;color:#4A5568">'
        "Python · pandas · scikit-learn<br>MySQL 8.0 · Streamlit · Plotly<br>SHAP · Power BI"
        "</div>"
        '<div class="sb-label" style="margin-top:.9rem">数据流</div>'
        '<div style="font-size:.8rem;line-height:1.75;color:#4A5568">'
        "原始 CSV → 清洗宽表 → MySQL（四表+视图）<br>→ SQL 分析 / EDA → 建模 → 本应用"
        "</div>",
        unsafe_allow_html=True,
    )

    PAGES[choice]()
    _footer()


if __name__ == "__main__":
    main()
