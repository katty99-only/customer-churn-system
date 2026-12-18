"""特征工程：唯一可信的特征定义入口。

设计原则
--------
1. **只用预测时可得的信息**：customerID 是标识符，不入模；Churn/ChurnFlag 是标签。
2. **避免冗余与泄漏**：TenureBucket / MonthlyBucket / IsNewCustomer / AvgMonthlyValue
   都是连续变量的派生结果，放进去只会重复计权，故不入模（它们仍保留在宽表里供 SQL/BI 用）。
3. **预处理只在训练集拟合**：所有编码、标准化都封在 Pipeline 里，
   由 sklearn 保证 fit 只发生在训练折上。
"""
from __future__ import annotations

import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

TARGET = "ChurnFlag"
ID_COL = "customerID"

NUMERIC_FEATURES = [
    "tenure",
    "MonthlyCharges",
    "TotalCharges",
    "ServiceCount",
]

BINARY_FEATURES = [
    "SeniorCitizen",
    "HasInternet",
]

CATEGORICAL_FEATURES = [
    "gender",
    "Partner",
    "Dependents",
    "PhoneService",
    "MultipleLines",
    "InternetService",
    "OnlineSecurity",
    "OnlineBackup",
    "DeviceProtection",
    "TechSupport",
    "StreamingTV",
    "StreamingMovies",
    "Contract",
    "PaperlessBilling",
    "PaymentMethod",
]

FEATURES = NUMERIC_FEATURES + BINARY_FEATURES + CATEGORICAL_FEATURES

# 明确记录"故意不用"的列及其原因，面试时可解释
EXCLUDED = {
    ID_COL: "客户编号，无业务含义，纳入会造成过拟合/伪特征",
    "Churn": "标签原文",
    TARGET: "标签",
    "SeniorCitizen_label": "与 SeniorCitizen 完全重复",
    "TenureBucket": "tenure 的分箱结果，与连续变量重复",
    "MonthlyBucket": "MonthlyCharges 的分箱结果，重复",
    "IsNewCustomer": "tenure==0 的派生标记，重复",
    "AvgMonthlyValue": "TotalCharges/tenure 的派生值，重复",
    "ContractMonths": "Contract 的有序编码，与独热编码重复",
}


def build_preprocessor() -> ColumnTransformer:
    """数值标准化 + 类别独热编码（未知类别忽略，保证线上不报错）。"""
    return ColumnTransformer(
        transformers=[
            ("num", StandardScaler(), NUMERIC_FEATURES),
            ("bin", "passthrough", BINARY_FEATURES),
            (
                "cat",
                OneHotEncoder(handle_unknown="ignore", sparse_output=False, drop="if_binary"),
                CATEGORICAL_FEATURES,
            ),
        ],
        remainder="drop",
        verbose_feature_names_out=False,
    )


def split_xy(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.Series]:
    X = df[FEATURES].copy()
    y = df[TARGET].astype(int).copy()
    return X, y


def feature_names_after_transform(pipeline: Pipeline) -> list[str]:
    """把 Pipeline 里的 preprocessor 展开成最终列名，用于解释系数/重要性。"""
    pre = pipeline.named_steps["preprocessor"]
    return list(pre.get_feature_names_out())
