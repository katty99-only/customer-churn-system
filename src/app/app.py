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

from src.app import views  # noqa: E402

PAGES = {
    "项目介绍": views.page_intro,
    "数据概览": views.page_overview,
    "流失分析": views.page_churn_analysis,
    "客户分群": views.page_segments,
    "流失预测": views.page_predict,
    "模型评估": views.page_evaluate,
    "业务建议": views.page_advice,
}


def main() -> None:
    st.set_page_config(
        page_title="客户流失分析及预测系统",
        page_icon="📉",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    st.sidebar.title("客户流失分析及预测系统")
    st.sidebar.caption("IBM Telco Churn · 7,043 客户")
    choice = st.sidebar.radio("导航", list(PAGES), label_visibility="collapsed")
    st.sidebar.divider()
    st.sidebar.markdown(
        """
**技术栈**
Python · pandas · scikit-learn · MySQL 8.0
Streamlit · Plotly · SHAP · Power BI

**数据流**
原始 CSV → 清洗宽表 → MySQL（四表+视图）
→ SQL 分析 / EDA → 建模 → 本应用

---
数据为公开教学数据集，非真实运营商数据。
        """
    )
    PAGES[choice]()


if __name__ == "__main__":
    main()
