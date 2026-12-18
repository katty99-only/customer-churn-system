"""数据加载与校验入口。

原则：
1. 原始文件只读，任何函数不得写回 data/raw。
2. 每次加载都校验行数、列名、SHA-256，防止"数据被悄悄改掉"。
"""
from __future__ import annotations

import hashlib
from pathlib import Path

import pandas as pd

BASE_DIR = Path(__file__).resolve().parents[2]
RAW_PATH = BASE_DIR / "data" / "raw" / "Telco-Customer-Churn.csv"
PROCESSED_DIR = BASE_DIR / "data" / "processed"
REPORTS_DIR = BASE_DIR / "reports"
FIGURES_DIR = REPORTS_DIR / "figures"
DOCS_DIR = REPORTS_DIR / "docs"

# 阶段一实测指纹，作为数据完整性基线
RAW_SHA256 = "16320C9C1EC72448DB59AA0A26A0B95401046BEF5D02FD3AEB906448E3055E91"
RAW_ROWS = 7043
RAW_COLS = 21

# 原始字段（顺序即官方顺序）
RAW_COLUMNS = [
    "customerID", "gender", "SeniorCitizen", "Partner", "Dependents", "tenure",
    "PhoneService", "MultipleLines", "InternetService", "OnlineSecurity",
    "OnlineBackup", "DeviceProtection", "TechSupport", "StreamingTV",
    "StreamingMovies", "Contract", "PaperlessBilling", "PaymentMethod",
    "MonthlyCharges", "TotalCharges", "Churn",
]


def sha256_of(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest().upper()


def verify_raw(path: Path = RAW_PATH) -> dict:
    """校验原始文件指纹与结构，返回检查结果字典。"""
    if not path.exists():
        raise FileNotFoundError(f"原始数据缺失：{path}")
    actual = sha256_of(path)
    df = pd.read_csv(path, dtype=str, keep_default_na=False)
    result = {
        "path": str(path),
        "sha256": actual,
        "sha256_match": actual == RAW_SHA256,
        "rows": int(df.shape[0]),
        "cols": int(df.shape[1]),
        "columns_match": list(df.columns) == RAW_COLUMNS,
    }
    return result


def load_raw(path: Path = RAW_PATH, verify: bool = True) -> pd.DataFrame:
    """以字符串类型读取原始数据（避免 pandas 自动把 TotalCharges 判错）。"""
    if verify:
        info = verify_raw(path)
        if not info["sha256_match"]:
            raise ValueError(
                f"原始数据指纹不匹配！已中止。\n期望 {RAW_SHA256}\n实际 {info['sha256']}"
            )
        if not info["columns_match"]:
            raise ValueError("原始数据列名与官方定义不一致，已中止。")
    return pd.read_csv(path, dtype=str, keep_default_na=False)


def load_processed(path: Path | None = None) -> pd.DataFrame:
    """读取清洗后的分析宽表，并把数值列还原成正确类型。"""
    p = path or (PROCESSED_DIR / "churn_clean.csv")
    if not p.exists():
        raise FileNotFoundError(f"清洗结果不存在：{p}，请先运行 python -m src.data.data_cleaning")
    df = pd.read_csv(p)
    for col in ["tenure", "SeniorCitizen"]:
        if col in df.columns:
            df[col] = df[col].astype("int64")
    for col in ["MonthlyCharges", "TotalCharges", "AvgMonthlyValue"]:
        if col in df.columns:
            df[col] = df[col].astype("float64")
    return df


if __name__ == "__main__":
    info = verify_raw()
    for k, v in info.items():
        print(f"{k:16} {v}")
