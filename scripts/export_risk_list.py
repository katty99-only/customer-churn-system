"""导出可直接交给运营的客户流失风险名单。

用法：
    python -m scripts.export_risk_list
    python -m scripts.export_risk_list --top 500

产物：
    reports/risk_list/客户流失风险名单.xlsx   （名单 / 分层汇总 / 口径说明 三个工作表）
    reports/risk_list/客户流失风险名单.csv    （仅名单，便于导入外呼系统）
"""
from __future__ import annotations

import argparse
from datetime import date
from pathlib import Path

from src.app.data import load_customers, load_meta, score_frame
from src.app.exports import build_csv, build_summary, build_workbook

OUT_DIR = Path(__file__).resolve().parents[1] / "reports" / "risk_list"


def main() -> int:
    ap = argparse.ArgumentParser(description="导出客户流失风险名单")
    ap.add_argument("--top", type=int, default=0, help="只导出前 N 名，默认全量")
    args = ap.parse_args()

    df, source = load_customers()
    meta = load_meta()
    scored = score_frame(df)
    if args.top > 0:
        scored = scored.sort_values("ChurnProbability", ascending=False).head(args.top).copy()

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    today = date.today().isoformat()
    xlsx_path = OUT_DIR / f"客户流失风险名单_{today}.xlsx"
    csv_path = OUT_DIR / f"客户流失风险名单_{today}.csv"

    xlsx_path.write_bytes(build_workbook(scored, meta))
    csv_path.write_bytes(build_csv(scored))

    summary = build_summary(scored)
    high = int((scored["RiskBand"] == "高风险").sum())
    exposure = float((scored["ChurnProbability"] * scored["MonthlyCharges"] * 12).sum())

    print(f"数据源：{source}")
    print(f"名单行数：{len(scored):,}　高风险：{high:,}")
    print(f"期望年损失合计：{exposure:,.2f}")
    print(summary.to_string(index=False))
    print(f"\n已写出：\n  {xlsx_path}  ({xlsx_path.stat().st_size:,} bytes)"
          f"\n  {csv_path}  ({csv_path.stat().st_size:,} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
