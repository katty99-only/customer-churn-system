"""SQL 分析执行器。

作用
----
读取 sql/*_analysis.sql 中的查询块（以 "-- @query: 名称" 分隔），
逐个执行、打印结果、保存为 CSV + Markdown，并写执行日志。

这样做的价值：
1. SQL 是"真跑过"的，而不是写在文档里的伪代码；
2. 任何一个查询报错都会立刻中断并报出文件名与查询名；
3. 结果可被 Power BI / Streamlit / 报告直接复用。

运行：
    python scripts/run_sql_analysis.py
"""
from __future__ import annotations

import re
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.db import get_engine  # noqa: E402

SQL_DIR = ROOT / "sql"
OUT_DIR = ROOT / "reports" / "sql_results"
LOG_DIR = ROOT / "logs"

BLOCK_RE = re.compile(r"^--\s*@query:\s*(.+?)\s*$", re.MULTILINE)


def query_df(engine, sql: str) -> pd.DataFrame:
    """用原生游标执行 SQL 并取回 DataFrame。

    不用 pd.read_sql 的原因：pandas 会把查询字符串交给 pymysql 做 % 参数格式化，
    只要 SQL 里出现 '%'（如 LIKE '%x%' 或 'Top 20%'）就会误判成格式化占位符而报错。
    这里让 args=None，pymysql 跳过格式化，SQL 原样执行。
    """
    raw = engine.raw_connection()
    try:
        cur = raw.cursor()
        cur.execute(sql)
        cols = [d[0] for d in cur.description] if cur.description else []
        rows = cur.fetchall() if cur.description else []
        df = pd.DataFrame(rows, columns=cols)
        cur.close()
        return df
    finally:
        raw.close()


def parse_blocks(sql_path: Path) -> list[tuple[str, str]]:
    text = sql_path.read_text(encoding="utf-8")
    matches = list(BLOCK_RE.finditer(text))
    blocks: list[tuple[str, str]] = []
    for i, m in enumerate(matches):
        name = m.group(1).strip()
        start = m.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        query = text[start:end].strip().rstrip(";").strip()
        if query:
            blocks.append((name, query))
    return blocks


def run_file(engine, sql_path: Path, log_lines: list[str]) -> int:
    blocks = parse_blocks(sql_path)
    print(f"\n=== {sql_path.name}（{len(blocks)} 个查询）===")
    for name, query in blocks:
        try:
            df = query_df(engine, query)
        except Exception as exc:  # noqa: BLE001
            print(f"[FAIL] {name}: {exc}")
            log_lines.append(f"FAIL\t{sql_path.name}\t{name}\t{exc}")
            raise
        out_csv = OUT_DIR / f"{sql_path.stem}__{name}.csv"
        df.to_csv(out_csv, index=False, encoding="utf-8-sig")
        log_lines.append(f"OK\t{sql_path.name}\t{name}\trows={len(df)}\tcols={df.shape[1]}")
        print(f"[OK] {name}  → {len(df)} 行 × {df.shape[1]} 列")
        with pd.option_context("display.max_columns", 30, "display.width", 200,
                               "display.unicode.east_asian_width", True):
            print(df.head(12).to_string(index=False))
            if len(df) > 12:
                print(f"    ... 共 {len(df)} 行")
    return len(blocks)


def write_markdown_summary(engine) -> None:
    """把所有结果汇总成一份可读的 SQL 分析报告。"""
    lines = ["# SQL 分析结果报告（阶段三）\n",
             f"- 生成时间：{datetime.now().isoformat(timespec='seconds')}",
             "- 数据源：MySQL 8.0.28 / 库 `churn_analytics`",
             "- 执行方式：`python scripts/run_sql_analysis.py`（逐条真实执行，非伪代码）\n"]
    for sql_file in sorted(SQL_DIR.glob("*_analysis.sql")):
        lines.append(f"\n## {sql_file.stem}\n")
        for name, query in parse_blocks(sql_file):
            df = query_df(engine, query)
            lines.append(f"\n### {name}\n")
            lines.append(f"返回 {len(df)} 行。\n")
            if len(df) <= 30:
                lines.append(df.to_markdown(index=False))
            else:
                lines.append(df.head(20).to_markdown(index=False))
                lines.append(f"\n> 仅展示前 20 行，完整结果见 `reports/sql_results/`。")
            lines.append("")
    (ROOT / "reports" / "docs" / "sql_analysis_report.md").write_text(
        "\n".join(lines), encoding="utf-8"
    )


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    engine = get_engine()

    log_lines: list[str] = [f"# SQL 执行日志 {datetime.now().isoformat(timespec='seconds')}"]
    total = 0
    for sql_file in sorted(SQL_DIR.glob("*_analysis.sql")):
        total += run_file(engine, sql_file, log_lines)

    write_markdown_summary(engine)
    log_lines.append(f"# 总计执行 {total} 条查询")
    (LOG_DIR / "sql_execution.log").write_text("\n".join(log_lines), encoding="utf-8")
    print(f"\n[OK] 共执行 {total} 条查询，结果已保存到 {OUT_DIR}")
    print(f"[OK] 汇总报告 reports/docs/sql_analysis_report.md")


if __name__ == "__main__":
    main()
