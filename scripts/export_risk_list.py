"""导出可直接交给运营的客户流失风险名单。

用法：
    python -m scripts.export_risk_list
    python -m scripts.export_risk_list --top 500
    python -m scripts.export_risk_list --budget 500000 --cost 80

产物：
    reports/risk_list/客户流失风险名单.xlsx   （名单 / 分层汇总 / 预算测算 / 口径说明）
    reports/risk_list/客户流失风险名单.csv    （仅名单，便于导入外呼系统）
"""
from __future__ import annotations

import argparse
from datetime import date
from pathlib import Path

from src.app.data import load_customers, load_meta, load_model, score_frame
from src.app.exports import build_csv, build_summary, build_workbook

OUT_DIR = Path(__file__).resolve().parents[1] / "reports" / "risk_list"


def main() -> int:
    ap = argparse.ArgumentParser(description="导出客户流失风险名单")
    ap.add_argument("--top", type=int, default=0, help="只导出前 N 名，默认全量")
    ap.add_argument("--budget", type=float, default=300_000,
                    help="年度挽留预算（元），用于生成「预算测算」表；传 0 则不生成")
    ap.add_argument("--cost", type=float, default=None,
                    help="单次触达成本（元/人），默认 12")
    ap.add_argument("--save-rate", type=float, default=None,
                    help="挽留成功率假设，默认 0.30")
    args = ap.parse_args()

    df, source = load_customers()
    meta = load_meta()
    scored = score_frame(df)
    if args.top > 0:
        scored = scored.sort_values("ChurnProbability", ascending=False).head(args.top).copy()
        keep_idx = scored.index
        explain_X = df.loc[keep_idx]
    else:
        explain_X = df

    # 名单带「主因」：SHAP 归因，单位对数几率，按 |贡献| 取前 3 个原始特征
    try:
        from src.app.explain import add_reasons

        scored = add_reasons(load_model(), explain_X, scored, k=3)
    except Exception as exc:  # noqa: BLE001  解释失败不阻断名单交付
        print(f"[WARN] 主因生成失败，名单将不含该列：{exc}")

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    today = date.today().isoformat()
    xlsx_path = OUT_DIR / f"客户流失风险名单_{today}.xlsx"
    csv_path = OUT_DIR / f"客户流失风险名单_{today}.csv"

    xlsx_path.write_bytes(build_workbook(
        scored, meta,
        budget=(args.budget if args.budget and args.budget > 0 else None),
        cost_per_contact=args.cost, save_rate=args.save_rate,
    ))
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
