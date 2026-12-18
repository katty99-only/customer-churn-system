"""应用层测试：用 Streamlit 官方 AppTest 真跑 7 个页面 + 批量打分。

这类测试的价值在于"页面真的能跑通"，比单测视图函数更接近真实演示场景。
"""
from __future__ import annotations

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]
PAGES = ["项目介绍", "数据概览", "流失分析", "客户分群", "流失预测", "模型评估", "业务建议"]


@pytest.fixture(scope="module")
def app():
    at = AppTest.from_file(str(ROOT / "src" / "app" / "app.py"), default_timeout=300)
    at.run()
    assert not at.exception, f"应用首页启动失败：{[e.value for e in at.exception]}"
    return at


@pytest.mark.parametrize("page", PAGES)
def test_page_runs(app, page):
    app.sidebar.radio[0].set_value(page)
    app.run()
    assert not app.exception, f"{page} 抛异常：{[e.value for e in app.exception]}"
    # 每个页面都应该至少有一段 markdown 标题
    assert len(app.markdown) > 0


def test_batch_scoring_button(app):
    """流失预测页的批量打分必须能跑通并出结果表。"""
    app.sidebar.radio[0].set_value("流失预测")
    app.run()
    assert not app.exception
    assert app.button, "预测页未找到打分按钮"
    app.button[0].click().run()
    assert not app.exception, f"打分失败：{[e.value for e in app.exception]}"
    assert len(app.dataframe) >= 1


def test_data_source_fallback(clean_df):
    """数据层必须能在 MySQL 断开时回退 CSV，且字段口径不变。"""
    from src.app.data import load_customers

    df, source = load_customers()
    assert len(df) == 7043
    assert "ValueSegment" in df.columns and "MonthlyBucket" in df.columns
    assert isinstance(source, str) and source
