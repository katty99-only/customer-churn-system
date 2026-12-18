"""pytest 公共夹具：统一路径、数据与模型加载。

约定：
- 所有测试都从真实产物（清洗后的 CSV、pickle 模型、json 指标）出发，
  不做任何 mock —— 这样任何一环被改坏，测试都会红。
- 依赖 MySQL 的用例统一使用 `db_engine` 夹具，连不上就整组 skip，
  保证"没起数据库也能跑完其余测试"。
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

DATA_DIR = ROOT / "data"
PROCESSED = DATA_DIR / "processed" / "churn_clean.csv"
MODEL_DIR = ROOT / "models"
REPORT_DIR = ROOT / "reports"


@pytest.fixture(scope="session")
def clean_df():
    from src.data.load_data import load_processed

    return load_processed()


@pytest.fixture(scope="session")
def model_bundle():
    import joblib

    model = joblib.load(MODEL_DIR / "churn_model.pkl")
    meta = json.loads((MODEL_DIR / "model_meta.json").read_text(encoding="utf-8"))
    metrics = json.loads((MODEL_DIR / "eval_metrics.json").read_text(encoding="utf-8"))
    return model, meta, metrics


@pytest.fixture(scope="session")
def db_engine():
    """MySQL 连接；不可用时整组跳过而不是失败。"""
    try:
        from src.db import get_engine
        from sqlalchemy import text

        engine = get_engine()
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return engine
    except Exception as exc:  # noqa: BLE001
        pytest.skip(f"MySQL 不可用，跳过数据库测试：{type(exc).__name__}: {exc}")
