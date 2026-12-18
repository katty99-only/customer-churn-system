"""Streamlit 应用冒烟测试：用官方 AppTest 真跑每个页面，检查是否抛异常。

不依赖浏览器，可在 CI 或本地命令行执行：
    python scripts/smoke_test_app.py
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from streamlit.testing.v1 import AppTest  # noqa: E402

PAGES = ["项目介绍", "数据概览", "流失分析", "客户分群", "流失预测", "模型评估", "业务建议"]


def main() -> int:
    failed = 0
    at = AppTest.from_file(str(ROOT / "src" / "app" / "app.py"), default_timeout=300)
    at.run()

    for page in PAGES:
        at.sidebar.radio[0].set_value(page)
        at.run()
        if at.exception:
            failed += 1
            print(f"[FAIL] {page}")
            for e in at.exception:
                print(f"        {e.value}")
            continue
        n_chart = len(at.get("plotly_chart")) if hasattr(at, "get") else 0
        n_df = len(at.dataframe)
        print(f"[OK]   {page:6}  图表 {n_chart} 个 / 表格 {n_df} 个 / markdown {len(at.markdown)} 段")

    # 额外验证：预测页的批量打分按钮能跑通
    at.sidebar.radio[0].set_value("流失预测")
    at.run()
    if at.button:
        at.button[0].click().run()
        if at.exception:
            failed += 1
            print("[FAIL] 批量打分按钮")
            for e in at.exception:
                print(f"        {e.value}")
        else:
            print("[OK]   批量打分按钮执行成功")

    print(f"\n结果：{len(PAGES) + 1 - failed}/{len(PAGES) + 1} 项通过")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
