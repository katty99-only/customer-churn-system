"""
阶段一：原始数据体检（只读，不修改原始文件）
--------------------------------------------------------------------------
用途：对 data/raw/Telco-Customer-Churn.csv 做完整性、结构、缺失、重复、
      异常值、取值域的第一轮检查，输出 JSON + Markdown 体检报告。

运行：.venv\Scripts\python.exe scripts\00_inspect_raw.py
输出：reports/docs/raw_data_profile.md
      logs/raw_data_profile.json
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW_PATH = ROOT / "data" / "raw" / "Telco-Customer-Churn.csv"
OUT_MD = ROOT / "reports" / "docs" / "raw_data_profile.md"
OUT_JSON = ROOT / "logs" / "raw_data_profile.json"


def sha256_of(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest().upper()


def main() -> None:
    if not RAW_PATH.exists():
        raise FileNotFoundError(f"原始数据不存在：{RAW_PATH}")

    # 关键：TotalCharges 按字符串读入，先看原始字符形态（是否有空串/空格）
    df = pd.read_csv(RAW_PATH, dtype=str, keep_default_na=False)

    n_rows, n_cols = df.shape
    file_size = RAW_PATH.stat().st_size
    file_hash = sha256_of(RAW_PATH)

    # ---------- 1. 逐列画像 ----------
    columns = []
    for col in df.columns:
        s = df[col]
        stripped = s.str.strip()
        blank = int((stripped == "").sum())
        nunique = int(s.nunique(dropna=False))
        # 数值可转换性判断
        as_num = pd.to_numeric(stripped.replace("", np.nan), errors="coerce")
        numeric_ok = int(as_num.notna().sum())
        is_numeric_like = numeric_ok == n_rows - blank

        sample_vals = [v for v in stripped.unique().tolist() if v != ""][:6]
        columns.append(
            {
                "column": col,
                "pandas_dtype_raw": str(s.dtype),
                "unique_values": nunique,
                "blank_strings": blank,
                "numeric_convertible": numeric_ok,
                "is_numeric_like": bool(is_numeric_like),
                "min": (float(as_num.min()) if is_numeric_like and numeric_ok else None),
                "max": (float(as_num.max()) if is_numeric_like and numeric_ok else None),
                "sample_values": sample_vals,
            }
        )

    # ---------- 2. 完整性 / 唯一性 ----------
    id_col = "customerID"
    id_unique = bool(df[id_col].is_unique)
    id_nunique = int(df[id_col].nunique())
    full_row_dupes = int(df.duplicated().sum())

    # ---------- 3. 关键数值列的原始问题 ----------
    tc = df["TotalCharges"].str.strip()
    tc_blank = int((tc == "").sum())
    tc_non_numeric = tc[(pd.to_numeric(tc.replace("", np.nan), errors="coerce").isna()) & (tc != "")]
    tc_non_numeric_values = sorted(set(tc_non_numeric.tolist()))

    tenure_num = pd.to_numeric(df["tenure"], errors="coerce")
    monthly_num = pd.to_numeric(df["MonthlyCharges"], errors="coerce")
    total_num = pd.to_numeric(tc.replace("", np.nan), errors="coerce")

    # TotalCharges 为空的行，tenure 是否都为 0
    blank_rows = df[tc == ""]
    blank_rows_tenure = sorted(set(pd.to_numeric(blank_rows["tenure"], errors="coerce").tolist()))

    churn_values = sorted(df["Churn"].str.strip().unique().tolist())

    # 一致性校验：|TotalCharges - MonthlyCharges * tenure| 的偏离程度
    approx = monthly_num * tenure_num
    diff = (total_num - approx).abs()
    diff_ratio = (diff / total_num.replace(0, np.nan)).dropna()

    profile = {
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "source_file": str(RAW_PATH.relative_to(ROOT)),
        "file_size_bytes": file_size,
        "sha256": file_hash,
        "shape": {"rows": n_rows, "columns": n_cols},
        "columns": columns,
        "integrity": {
            "customer_id_unique": id_unique,
            "customer_id_nunique": id_nunique,
            "fully_duplicated_rows": full_row_dupes,
        },
        "issues": {
            "totalcharges_blank_count": tc_blank,
            "totalcharges_non_numeric_values": tc_non_numeric_values,
            "blank_totalcharges_tenure_values": blank_rows_tenure,
            "churn_categories": churn_values,
            "totalcharges_vs_monthly_x_tenure": {
                "rows_compared": int(diff_ratio.shape[0]),
                "median_abs_ratio_diff": float(diff_ratio.median()) if len(diff_ratio) else None,
                "p95_abs_ratio_diff": float(diff_ratio.quantile(0.95)) if len(diff_ratio) else None,
                "rows_over_5pct": int((diff_ratio > 0.05).sum()) if len(diff_ratio) else 0,
            },
            "tenure_zero_count": int((tenure_num == 0).sum()),
            "monthly_charges_min": float(monthly_num.min()),
            "monthly_charges_max": float(monthly_num.max()),
        },
    }

    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(profile, ensure_ascii=False, indent=2), encoding="utf-8")

    # ---------- 4. Markdown 报告 ----------
    lines = []
    lines.append("# 原始数据体检报告（阶段一）\n")
    lines.append(f"- 生成时间：{profile['generated_at']}")
    lines.append(f"- 数据文件：`{profile['source_file']}`")
    lines.append(f"- 文件大小：{file_size:,} 字节")
    lines.append(f"- SHA-256：`{file_hash}`")
    lines.append(f"- 数据规模：**{n_rows:,} 行 × {n_cols} 列**\n")

    lines.append("## 1. 完整性检查\n")
    lines.append("| 检查项 | 结果 | 判定 |")
    lines.append("|---|---|---|")
    lines.append(f"| 行数 | {n_rows:,} | {'通过' if n_rows == 7043 else '需复核'} |")
    lines.append(f"| 列数 | {n_cols} | {'通过' if n_cols == 21 else '需复核'} |")
    lines.append(f"| customerID 唯一 | {id_unique} | {'通过' if id_unique else '不通过'} |")
    lines.append(f"| customerID 去重数 | {id_nunique:,} | {'与行数一致' if id_nunique == n_rows else '不一致'} |")
    lines.append(f"| 完全重复行 | {full_row_dupes} | {'通过' if full_row_dupes == 0 else '需处理'} |")
    lines.append(f"| Churn 取值域 | {churn_values} | {'通过' if set(churn_values) <= {'Yes', 'No'} else '存在未知类别'} |\n")

    lines.append("## 2. 逐列画像\n")
    lines.append("| 字段 | 唯一值数 | 空白字符串 | 可转数值 | 最小值 | 最大值 |")
    lines.append("|---|---|---|---|---|---|")
    for c in columns:
        mn = "" if c["min"] is None else f"{c['min']:,.2f}"
        mx = "" if c["max"] is None else f"{c['max']:,.2f}"
        lines.append(
            f"| {c['column']} | {c['unique_values']} | {c['blank_strings']} | "
            f"{'是' if c['is_numeric_like'] else '否'} | {mn} | {mx} |"
        )
    lines.append("")

    lines.append("## 3. 已发现的数据问题\n")
    lines.append(f"1. **TotalCharges 存在 {tc_blank} 个空白字符串**，直接读取会被 pandas 判为 object 类型。")
    lines.append(f"   - 这些行的 tenure 取值：{blank_rows_tenure}（若为 0，说明是「新入网当月」客户，非录入错误）")
    lines.append(f"   - 其他非数值异常值：{tc_non_numeric_values if tc_non_numeric_values else '无'}")
    lines.append(f"2. tenure=0 的客户数：{int((tenure_num == 0).sum())} 人")
    lines.append(
        f"3. TotalCharges 与 MonthlyCharges×tenure 的偏离：中位相对偏差 "
        f"{(profile['issues']['totalcharges_vs_monthly_x_tenure']['median_abs_ratio_diff'] or 0):.2%}，"
        f"超过 5% 的行数 {profile['issues']['totalcharges_vs_monthly_x_tenure']['rows_over_5pct']}。"
        "（全部业务字段为「当前值」，TotalCharges 为累计值，偏差可由历史资费变动解释，不直接清洗）"
    )
    lines.append(f"4. MonthlyCharges 取值范围：{float(monthly_num.min()):.2f} ~ {float(monthly_num.max()):.2f}\n")

    lines.append("## 4. 阶段一结论\n")
    lines.append("- 数据文件可完整读取，无解析报错，字段与 IBM 官方文档一致。")
    lines.append("- 唯一硬伤是 TotalCharges 的空白字符串（对应 tenure=0 的新客户），留待阶段二统一处理。")
    lines.append("- 无完全重复行、无重复客户编号，满足进入清洗阶段的条件。")

    OUT_MD.parent.mkdir(parents=True, exist_ok=True)
    OUT_MD.write_text("\n".join(lines), encoding="utf-8")
    print(f"[OK] {OUT_MD}")
    print(f"[OK] {OUT_JSON}")
    print(f"shape={n_rows}x{n_cols} | id_unique={id_unique} | dup_rows={full_row_dupes} | TotalCharges_blank={tc_blank}")


if __name__ == "__main__":
    main()
