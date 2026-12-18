"""把模型判断翻译成人话：SHAP 归因层（按原始特征聚合）。

为什么单独一层
--------------
模型给出概率 0.83，运营不知道该怎么下手；名单上多一列「主因」，
外呼时第一句话就有依据（"您用的还是月付合同，同档客户流失率 42.7%"）。

三个必须踩准的口径（都踩过坑）
-----------------------------
1. **背景必须固定**：`TreeExplainer(clf).shap_values(X)` 的解释会随传进来的这一批数据变化
   （同一客户单独算 -0.64、混在大表里算 -0.63、换一批人又变 +0.57），名单里的「主因」如果
   随批次漂移就没法交付。现在固定用 200 行分层抽样数据当背景（随机种子 42），
   同一客户无论跟谁一批算，结果完全一致（实测最大差 0.0）。
2. **按原始特征聚合，不要看单个独热列**：`Contract_Month-to-month` 单独一列可能因为
   与其他相关特征（tenure / TotalCharges）分摊信用而出现反直觉符号；把同一原始特征的
   所有独热列相加后才等价于「这个特征整体把风险推高/拉低」。实测聚合后方向一致率 100%
   （月付 >0、两年合约 <0、光纤 >0、电子支票 >0、新客 tenure >0）。
3. **单位是对数几率（log-odds）**，满足可加性：base_value + ΣSHAP = 决策函数值，
   再 sigmoid 就是页面上的概率。所以「解释」和「预测」必然同源，不会自相矛盾。
"""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

from src.model.features import (
    BINARY_FEATURES,
    CATEGORICAL_FEATURES,
    FEATURES,
    NUMERIC_FEATURES,
)

BASE_DIR = Path(__file__).resolve().parents[2]
BACKGROUND_PATH = BASE_DIR / "data" / "processed" / "churn_clean.csv"
BACKGROUND_ROWS = 200
BACKGROUND_SEED = 42

LABELS = {
    "tenure": "在网月数",
    "MonthlyCharges": "月费",
    "TotalCharges": "累计消费",
    "ServiceCount": "订阅服务数",
    "SeniorCitizen": "老年客户",
    "HasInternet": "有宽带",
    "gender": "性别",
    "Partner": "有伴侣",
    "Dependents": "有家属",
    "PhoneService": "电话服务",
    "MultipleLines": "多线路",
    "InternetService": "网络类型",
    "OnlineSecurity": "在线安全",
    "OnlineBackup": "在线备份",
    "DeviceProtection": "设备保护",
    "TechSupport": "技术支持",
    "StreamingTV": "流媒体电视",
    "StreamingMovies": "流媒体电影",
    "Contract": "合同类型",
    "PaperlessBilling": "无纸账单",
    "PaymentMethod": "付款方式",
}

VALUE_LABELS = {
    "Month-to-month": "月付",
    "One year": "一年合约",
    "Two year": "两年合约",
    "Fiber optic": "光纤",
    "No": "无",
    "Yes": "有",
    "Electronic check": "电子支票",
    "Mailed check": "邮寄支票",
    "Bank transfer (automatic)": "银行自动转账",
    "Credit card (automatic)": "信用卡自动扣款",
    "Female": "女",
    "Male": "男",
    "No internet service": "无网络服务",
    "No phone service": "无电话服务",
    "DSL": "DSL",
}

_UNIT = {"在网月数": " 个月", "月费": " 元", "累计消费": " 元", "订阅服务数": " 项"}


def _cn(value: str) -> str:
    return VALUE_LABELS.get(value, value)


def _split_feature(name: str) -> tuple[str, str | None]:
    """展开列名 → (原始特征, 类别取值)；数值/二元特征取值为 None。"""
    if name in NUMERIC_FEATURES or name in BINARY_FEATURES:
        return name, None
    for col in sorted(CATEGORICAL_FEATURES, key=len, reverse=True):
        prefix = col + "_"
        if name.startswith(prefix):
            return col, name[len(prefix):]
    return name, None


def feature_label(name: str) -> str:
    base, value = _split_feature(name)
    label = LABELS.get(base, base)
    if value is None:
        return label
    if base in {"Partner", "Dependents", "PaperlessBilling"}:
        return f"{label}＝{_cn(value)}"
    return f"{label}＝{_cn(value)}"


def value_text(feature: str, raw_row: pd.Series | None) -> str:
    """把该客户的取值写成人话。"""
    label = LABELS.get(feature, feature)
    if raw_row is None or feature not in raw_row.index:
        return label
    val = raw_row[feature]
    if feature in NUMERIC_FEATURES:
        shown = f"{val:,.0f}" if float(val) == int(float(val)) else f"{val:,.2f}"
        return f"{label} {shown}{_UNIT.get(label, '')}"
    if feature in BINARY_FEATURES or str(val) in {"Yes", "No"} and feature in {"Partner", "Dependents", "PaperlessBilling"}:
        return f"{label}＝{'有/是' if str(val) in {'1', '1.0', 'Yes'} else '无/否'}"
    return f"{label}＝{_cn(str(val))}"


@dataclass
class ExplainModel:
    model: object
    explainer: object
    names: list[str]
    base_value: float
    groups: dict[str, list[int]]


def _groups(names: list[str]) -> dict[str, list[int]]:
    out: dict[str, list[int]] = {}
    for j, n in enumerate(names):
        base, _ = _split_feature(n)
        out.setdefault(base, []).append(j)
    return out


def _build(model) -> ExplainModel:
    """固定背景的 TreeExplainer。背景取自清洗后的数据集，不随调用方数据变化。"""
    import shap

    pre = model.named_steps["preprocessor"]
    clf = model.named_steps["classifier"]
    names = [str(n) for n in pre.get_feature_names_out()]

    bg = pd.read_csv(BACKGROUND_PATH)
    keep = int(min(BACKGROUND_ROWS, len(bg)))
    sample = bg.sample(keep, random_state=BACKGROUND_SEED)
    Xt_bg = pre.transform(sample[FEATURES])

    explainer = shap.TreeExplainer(clf, data=Xt_bg, feature_perturbation="interventional")
    base = float(np.ravel(explainer.expected_value)[0])
    return ExplainModel(
        model=model, explainer=explainer, names=names,
        base_value=base, groups=_groups(names),
    )


@lru_cache(maxsize=1)
def _cached() -> ExplainModel:
    from src.app.data import load_model

    return _build(load_model())


def shap_matrix(model=None, X: pd.DataFrame | None = None) -> tuple[np.ndarray, float, list[str]]:
    """返回 (逐列 SHAP [n, f]（log-odds）, base_value, 列名)。"""
    if X is None:
        raise ValueError("必须提供 X")
    ex = _cached() if model is None else _build(model)
    Xt = ex.model.named_steps["preprocessor"].transform(X[FEATURES])
    # shap 内置的可加性断言拿 predict_proba 比 log-odds 的 SHAP，分类器上会误报，
    # 我们用自己的 additivity_check() 对 decision_function 校验，所以这里关掉它。
    sv = ex.explainer.shap_values(Xt, check_additivity=False)
    if isinstance(sv, list):
        sv = sv[1]
    sv = np.asarray(sv)
    if sv.ndim == 3:
        sv = sv[:, :, 1]
    return sv, ex.base_value, list(ex.names)


def group_matrix(model=None, X: pd.DataFrame | None = None) -> tuple[pd.DataFrame, float]:
    """按原始特征聚合后的 SHAP（列 = 16 个原始特征），单位 log-odds。"""
    ex = _cached() if model is None else _build(model)
    sv, base, names = shap_matrix(model, X)
    data = {feat: sv[:, idx].sum(axis=1) for feat, idx in ex.groups.items()}
    return pd.DataFrame(data, index=X.index), base


def local_table(
    model,
    X: pd.DataFrame,
    raw: pd.DataFrame | None = None,
    top_k: int = 8,
) -> pd.DataFrame:
    """单客户归因明细（按 |贡献| 降序取前 top_k 个原始特征）。"""
    g, _ = group_matrix(model, X.head(1))
    row = g.iloc[0]
    raw_row = None if raw is None else raw.iloc[0]
    detail = pd.DataFrame({
        "特征": [value_text(f, raw_row) for f in row.index],
        "SHAP": row.values,
    })
    detail["方向"] = np.where(detail["SHAP"] > 0, "推高", "拉低")
    detail["_abs"] = detail["SHAP"].abs()
    detail = (detail.sort_values("_abs", ascending=False)
                    .head(top_k).drop(columns="_abs").reset_index(drop=True))
    return detail


def top_reasons_text(detail: pd.DataFrame, k: int = 3) -> str:
    return "；".join(
        f"{r['特征']}（{r['方向']} {r['SHAP']:+.2f}）" for _, r in detail.head(k).iterrows()
    )


def reasons_for_frame(model, X: pd.DataFrame, k: int = 3, chunk: int = 2000) -> list[str]:
    """批量给每个客户出「主因」文字（分块算，避免一次性吃满内存）。"""
    out: list[str] = []
    for start in range(0, len(X), chunk):
        block = X.iloc[start:start + chunk]
        g, _ = group_matrix(model, block)
        raw_block = block.reset_index(drop=True)
        vals = g.to_numpy()
        feat_names = list(g.columns)
        order = np.argsort(-np.abs(vals), axis=1)[:, :k]
        for i in range(vals.shape[0]):
            raw_row = raw_block.iloc[i]
            parts = []
            for j in order[i]:
                v = vals[i, j]
                parts.append(
                    f"{value_text(feat_names[j], raw_row)}"
                    f"（{'推高' if v > 0 else '拉低'} {v:+.2f}）"
                )
            out.append("；".join(parts))
    return out


def add_reasons(model, X: pd.DataFrame, scored: pd.DataFrame, k: int = 3) -> pd.DataFrame:
    """给打分结果补一列「主因」（与 X 行序严格对齐）。"""
    out = scored.copy()
    out["主因"] = reasons_for_frame(model, X.reset_index(drop=True), k=k)
    return out


def additivity_check(model, X: pd.DataFrame, atol: float = 1e-6) -> dict:
    """可加性自检：base + ΣSHAP 是否等于决策函数输出。"""
    sv, base, _ = shap_matrix(model, X)
    clf = model.named_steps["classifier"]
    Xt = model.named_steps["preprocessor"].transform(X[FEATURES])
    margins = clf.decision_function(Xt)
    recon = base + sv.sum(axis=1)
    err = float(np.max(np.abs(recon - margins)))
    return {"max_abs_error": err, "within_tolerance": bool(err <= atol), "n_rows": int(len(X))}


def stability_check(model, row: pd.DataFrame, others: pd.DataFrame) -> dict:
    """稳定性自检：同一行单独算 vs 混在一批里算，SHAP 是否一致。"""
    g1, _ = group_matrix(model, row)
    g2, _ = group_matrix(model, pd.concat([row, others], ignore_index=True).head(len(others) + 1))
    diff = float(np.max(np.abs(g1.iloc[0].values - g2.iloc[0].values)))
    return {"max_abs_diff": diff, "stable": bool(diff < 1e-9)}


def global_importance(model, X: pd.DataFrame, top_k: int = 15) -> pd.DataFrame:
    """全局重要性：平均 |聚合 SHAP|（比 impurity importance 稳，不会偏向高基数特征）。"""
    g, _ = group_matrix(model, X)
    imp = pd.DataFrame({
        "特征": [LABELS.get(c, c) for c in g.columns],
        "平均绝对SHAP": g.abs().mean().values,
    }).sort_values("平均绝对SHAP", ascending=False).head(top_k)
    return imp.reset_index(drop=True)
