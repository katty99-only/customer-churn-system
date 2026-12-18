"""阶段五（1/2）：模型训练、交叉验证对比与择优保存。

流程（严格防泄漏）
------------------
1. 固定分层切分：80% 训练 / 20% 测试，测试集**只在最终评估时碰一次**。
2. 训练集内部做 5 折 StratifiedKFold 交叉验证，预处理封装在 Pipeline 里，
   每折只在该折训练部分 fit。
3. 阈值不在测试集上调：用训练集 OOF（out-of-fold）预测挑 F1 最优阈值。
4. 择优依据 CV 的 PR-AUC（不平衡数据下比 ROC-AUC 更敏感）。
5. SMOTE 只在 Pipeline 内部对训练折生效，绝不触碰验证/测试数据。

运行：
    python -m src.model.train_model
"""
from __future__ import annotations

import json
import time
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from imblearn.over_sampling import SMOTE
from imblearn.pipeline import Pipeline as ImbPipeline
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, f1_score, precision_recall_curve, roc_auc_score
from sklearn.model_selection import StratifiedKFold, cross_val_predict, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.tree import DecisionTreeClassifier

from src.data.load_data import BASE_DIR, PROCESSED_DIR, load_processed
from src.model.features import FEATURES, build_preprocessor, split_xy

MODEL_DIR = BASE_DIR / "models"
REPORT_DIR = BASE_DIR / "reports"
LOG_DIR = BASE_DIR / "logs"

RANDOM_STATE = 42
TEST_SIZE = 0.2

MODEL_DEFS = {
    "LogisticRegression": lambda: LogisticRegression(
        C=1.0, max_iter=2000, class_weight="balanced", random_state=RANDOM_STATE
    ),
    "DecisionTree": lambda: DecisionTreeClassifier(
        max_depth=5, min_samples_leaf=50, class_weight="balanced", random_state=RANDOM_STATE
    ),
    "RandomForest": lambda: RandomForestClassifier(
        n_estimators=400, max_depth=12, min_samples_leaf=5,
        class_weight="balanced_subsample", n_jobs=-1, random_state=RANDOM_STATE,
    ),
    "GradientBoosting": lambda: GradientBoostingClassifier(
        n_estimators=200, learning_rate=0.05, max_depth=3, random_state=RANDOM_STATE
    ),
}


def build_pipeline(estimator, use_smote: bool = False):
    """预处理 + (可选 SMOTE) + 分类器。

    SMOTE 必须放在 Pipeline 内部，才会"只在当前训练折上过采样"，
    否则验证折会被合成样本污染，指标虚高。
    """
    steps = [("preprocessor", build_preprocessor())]
    if use_smote:
        steps.append(("smote", SMOTE(random_state=RANDOM_STATE, k_neighbors=5)))
    steps.append(("classifier", estimator))
    return ImbPipeline(steps) if use_smote else Pipeline(steps)


def best_threshold(y_true: np.ndarray, proba: np.ndarray) -> tuple[float, float]:
    """在给定数据上找 F1 最大的阈值（只能用于训练集 OOF 预测）。"""
    prec, rec, thr = precision_recall_curve(y_true, proba)
    f1 = np.divide(2 * prec * rec, prec + rec, out=np.zeros_like(prec), where=(prec + rec) > 0)
    idx = int(np.argmax(f1[:-1])) if len(thr) else 0
    return float(thr[idx]) if len(thr) else 0.5, float(f1[idx])


def run() -> pd.DataFrame:
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    LOG_DIR.mkdir(parents=True, exist_ok=True)

    df = load_processed()
    X, y = split_xy(df)

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=TEST_SIZE, stratify=y, random_state=RANDOM_STATE
    )
    train_ids = df.loc[X_train.index, "customerID"]
    test_ids = df.loc[X_test.index, "customerID"]

    print(f"训练集 {len(X_train):,}（流失率 {y_train.mean():.2%}） / 测试集 {len(X_test):,}（流失率 {y_test.mean():.2%}）")
    print(f"特征数（原始列）：{len(FEATURES)}\n")

    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=RANDOM_STATE)
    results = []
    oof_store: dict[str, np.ndarray] = {}

    for name, factory in MODEL_DEFS.items():
        for use_smote in (False, True):
            tag = f"{name}{'+SMOTE' if use_smote else ''}"
            t0 = time.time()
            pipe = build_pipeline(factory(), use_smote=use_smote)
            proba_oof = cross_val_predict(pipe, X_train, y_train, cv=cv, method="predict_proba", n_jobs=-1)[:, 1]
            thr, f1_oof = best_threshold(y_train.to_numpy(), proba_oof)
            pred_oof = (proba_oof >= thr).astype(int)

            results.append({
                "模型": tag,
                "CV_ROC_AUC": roc_auc_score(y_train, proba_oof),
                "CV_PR_AUC": average_precision_score(y_train, proba_oof),
                "CV_F1(最优阈值)": f1_oof,
                "阈值": thr,
                "训练耗时(s)": round(time.time() - t0, 1),
            })
            oof_store[tag] = proba_oof
            print(f"[CV] {tag:28} PR-AUC={results[-1]['CV_PR_AUC']:.4f}  F1={f1_oof:.4f}  thr={thr:.2f}  ({results[-1]['训练耗时(s)']}s)")

    res = pd.DataFrame(results).sort_values("CV_PR_AUC", ascending=False).reset_index(drop=True)
    res.to_csv(REPORT_DIR / "model_comparison.csv", index=False, encoding="utf-8-sig")
    print("\n" + res.round(4).to_string(index=False))

    # ---------- 择优：CV PR-AUC 最高 ----------
    best_tag = res.iloc[0]["模型"]
    best_thr = float(res.iloc[0]["阈值"])
    base_name, has_smote = best_tag.replace("+SMOTE", ""), "+SMOTE" in best_tag
    print(f"\n最优模型：{best_tag}（CV PR-AUC={res.iloc[0]['CV_PR_AUC']:.4f}）")

    final_pipe = build_pipeline(MODEL_DEFS[base_name](), use_smote=has_smote)
    final_pipe.fit(X_train, y_train)

    joblib.dump(final_pipe, MODEL_DIR / "churn_model.pkl")
    (MODEL_DIR / "test_ids.json").write_text(json.dumps(list(test_ids), ensure_ascii=False), encoding="utf-8")
    (MODEL_DIR / "train_ids.json").write_text(json.dumps(list(train_ids), ensure_ascii=False), encoding="utf-8")

    meta = {
        "model_name": best_tag,
        "estimator": base_name,
        "use_smote": has_smote,
        "threshold": best_thr,
        "features": FEATURES,
        "numeric_features": [c for c in FEATURES],
        "train_size": len(X_train),
        "test_size": len(X_test),
        "train_churn_rate": float(y_train.mean()),
        "test_churn_rate": float(y_test.mean()),
        "random_state": RANDOM_STATE,
        "cv_folds": 5,
        "selection_metric": "CV PR-AUC",
        "cv_scores": res.set_index("模型").to_dict(orient="index"),
    }
    (MODEL_DIR / "model_meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"[OK] 模型已保存 models/churn_model.pkl（阈值 {best_thr:.3f}）")
    print(f"[OK] 元数据 models/model_meta.json")
    print(f"[OK] 对比表 reports/model_comparison.csv")
    return res


if __name__ == "__main__":
    run()
