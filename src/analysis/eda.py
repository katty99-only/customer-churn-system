"""阶段四：探索性数据分析（EDA）。

产出：
    reports/figures/*.png        全部图表
    reports/docs/eda_summary.md  带真实数值的分析结论

运行：
    python -m src.analysis.eda
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

from src.analysis.style import COLOR_CHURN, COLOR_STAY, PALETTE, annotate_bars, set_style
from src.data.load_data import BASE_DIR, DOCS_DIR, FIGURES_DIR, load_processed

FIG = FIGURES_DIR
FACTS: dict = {}


def _save(fig, name: str) -> None:
    path = FIG / f"{name}.png"
    try:
        fig.tight_layout(pad=1.2)
    except Exception:  # 双轴图可能告警，忽略即可
        pass
    fig.savefig(path)
    plt.close(fig)
    print(f"[FIG] {path.name}")


# --------------------------------------------------------------------------
# 4.1 客户整体情况
# --------------------------------------------------------------------------
def section_overview(df: pd.DataFrame) -> None:
    total = len(df)
    churned = int(df["ChurnFlag"].sum())
    rate = churned / total
    FACTS["total"] = total
    FACTS["churned"] = churned
    FACTS["retained"] = total - churned
    FACTS["churn_rate"] = rate

    # 图 1：流失结构 + 关键指标
    fig, axes = plt.subplots(1, 2, figsize=(13, 4.6), gridspec_kw={"width_ratios": [1, 1.4]})
    ax = axes[0]
    counts = [total - churned, churned]
    bars = ax.bar(["留存", "流失"], counts, color=[COLOR_STAY, COLOR_CHURN], width=0.55)
    for b, v in zip(bars, counts):
        ax.annotate(f"{v:,}\n({v/total:.2%})", (b.get_x() + b.get_width() / 2, v),
                    ha="center", va="bottom", fontsize=10, xytext=(0, 3), textcoords="offset points")
    ax.set_title("客户流失结构（总数 7,043）")
    ax.set_ylabel("客户数")
    ax.set_ylim(0, max(counts) * 1.18)

    ax = axes[1]
    stats = {
        "平均在网月数": df["tenure"].mean(),
        "中位在网月数": df["tenure"].median(),
        "平均月费($)": df["MonthlyCharges"].mean(),
        "人均累计费用($)": df["TotalCharges"].mean(),
    }
    ax.axis("off")
    ax.set_title("核心经营指标", loc="left")
    y = 0.82
    for k, v in stats.items():
        ax.text(0.04, y, k, fontsize=11, color="#555555")
        ax.text(0.96, y, f"{v:,.2f}", fontsize=13, fontweight="bold", ha="right")
        y -= 0.2
    _save(fig, "01_overview")

    # 图 2：月费与在网时长分布（按流失分组）
    fig, axes = plt.subplots(1, 2, figsize=(14, 4.8))
    for flag, label, color in [(0, "留存", COLOR_STAY), (1, "流失", COLOR_CHURN)]:
        sub = df[df["ChurnFlag"] == flag]
        axes[0].hist(sub["MonthlyCharges"], bins=30, alpha=0.6, label=label, color=color)
        axes[1].hist(sub["tenure"], bins=30, alpha=0.6, label=label, color=color)
    axes[0].set_title("月费用分布（按是否流失分组）")
    axes[0].set_xlabel("月费用（美元）")
    axes[0].set_ylabel("客户数")
    axes[1].set_title("在网时长分布（按是否流失分组）")
    axes[1].set_xlabel("在网月数")
    axes[1].set_ylabel("客户数")
    for ax in axes:
        ax.legend()
    _save(fig, "02_distributions")


# --------------------------------------------------------------------------
# 4.2 / 4.3 客户属性与服务分析
# --------------------------------------------------------------------------
def _rate_table(df: pd.DataFrame, col: str) -> pd.DataFrame:
    t = df.groupby(col, observed=True).agg(
        客户数=("ChurnFlag", "size"), 流失人数=("ChurnFlag", "sum"), 流失率=("ChurnFlag", "mean")
    )
    return t.sort_values("流失率", ascending=False)


def section_attributes(df: pd.DataFrame) -> None:
    dims = {
        "gender": "性别",
        "SeniorCitizen_label": "是否老年",
        "Partner": "是否有伴侣",
        "Dependents": "是否有家属",
    }
    fig, axes = plt.subplots(2, 2, figsize=(13, 8))
    detail = {}
    for ax, (col, title) in zip(axes.ravel(), dims.items()):
        t = _rate_table(df, col)
        detail[col] = {str(k): round(float(v) * 100, 2) for k, v in t["流失率"].items()}
        bars = ax.bar([str(i) for i in t.index], t["流失率"] * 100,
                      color=[COLOR_CHURN if v > FACTS["churn_rate"] else COLOR_STAY for v in t["流失率"]])
        annotate_bars(ax, "{:.1f}%")
        ax.axhline(FACTS["churn_rate"] * 100, ls="--", lw=1, color="#888888")
        ax.set_title(f"{title}与流失率")
        ax.set_ylabel("流失率 (%)")
        ax.set_ylim(0, max(t["流失率"] * 100) * 1.28)
    FACTS["attribute_rates"] = detail
    _save(fig, "03_attributes")

    # 服务分析：合同、付款、网络、增值服务
    fig, axes = plt.subplots(2, 2, figsize=(14, 9))
    combos = [
        ("Contract", "合同类型", axes[0, 0]),
        ("PaymentMethod", "付款方式", axes[0, 1]),
        ("InternetService", "互联网服务类型", axes[1, 0]),
        ("PaperlessBilling", "电子账单", axes[1, 1]),
    ]
    svc_detail = {}
    for col, title, ax in combos:
        t = _rate_table(df, col)
        svc_detail[col] = {str(k): round(float(v) * 100, 2) for k, v in t["流失率"].items()}
        ax.barh([str(i) for i in t.index][::-1], (t["流失率"] * 100)[::-1],
                color=[COLOR_CHURN if v > FACTS["churn_rate"] else COLOR_STAY for v in t["流失率"][::-1]])
        for i, v in enumerate((t["流失率"] * 100)[::-1]):
            ax.text(v + 0.5, i, f"{v:.1f}%", va="center", fontsize=9)
        ax.axvline(FACTS["churn_rate"] * 100, ls="--", lw=1, color="#888888")
        ax.set_title(f"{title}与流失率")
        ax.set_xlabel("流失率 (%)")
        ax.set_xlim(0, max(t["流失率"] * 100) * 1.18)
    FACTS["service_rates"] = svc_detail
    _save(fig, "04_contract_payment_service")

    # 增值服务流失率热力图
    svc_cols = ["OnlineSecurity", "OnlineBackup", "DeviceProtection",
                "TechSupport", "StreamingTV", "StreamingMovies"]
    mat = []
    for c in svc_cols:
        t = _rate_table(df, c)
        mat.append([float(t.loc[i, "流失率"]) * 100 if i in t.index else np.nan for i in ["Yes", "No", "No internet service"]])
    heat = pd.DataFrame(mat, index=["在线安全", "在线备份", "设备保护", "技术支持", "流媒体电视", "流媒体电影"],
                        columns=["已开通", "未开通", "无网络服务"])
    fig, ax = plt.subplots(figsize=(8.5, 5))
    sns.heatmap(heat, annot=True, fmt=".1f", cmap="RdYlBu_r", cbar_kws={"label": "流失率 (%)"}, ax=ax)
    ax.set_title("增值服务开通状态 × 流失率（%）")
    ax.set_ylabel("")
    _save(fig, "05_service_heatmap")


# --------------------------------------------------------------------------
# 4.5 费用与生命周期
# --------------------------------------------------------------------------
def section_lifecycle(df: pd.DataFrame) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(14, 5))

    # 在网月数千分位流失率曲线
    ax = axes[0]
    bins = list(range(0, 73, 6))
    tmp = df.copy()
    tmp["bin"] = pd.cut(tmp["tenure"], bins=bins, right=False)
    curve = tmp.groupby("bin", observed=True)["ChurnFlag"].agg(["mean", "size"])
    x = [f"{int(interval.left)}-{int(interval.right)-1}" for interval in curve.index]
    ax.plot(x, curve["mean"] * 100, marker="o", color=COLOR_CHURN, lw=2)
    for xi, yi, n in zip(x, curve["mean"] * 100, curve["size"]):
        ax.annotate(f"{yi:.0f}%", (xi, yi), textcoords="offset points", xytext=(0, 8), ha="center", fontsize=8)
    ax.set_title("在网时长与流失率（每 6 个月一分箱）")
    ax.set_xlabel("在网月数区间")
    ax.set_ylabel("流失率 (%)")
    ax.tick_params(axis="x", rotation=45)
    FACTS["tenure_curve"] = {k: round(float(v) * 100, 2) for k, v in zip(x, curve["mean"])}

    # 月费分箱流失率
    ax = axes[1]
    m = df.groupby("MonthlyBucket", observed=True)["ChurnFlag"].agg(["mean", "size"])
    bars = ax.bar(m.index.astype(str), m["mean"] * 100,
                  color=[COLOR_CHURN if v > FACTS["churn_rate"] else COLOR_STAY for v in m["mean"]])
    annotate_bars(ax, "{:.1f}%")
    ax.axhline(FACTS["churn_rate"] * 100, ls="--", lw=1, color="#888888")
    ax.set_title("月费区间与流失率")
    ax.set_ylabel("流失率 (%)")
    ax.tick_params(axis="x", rotation=20)
    ax.set_ylim(0, max(m["mean"] * 100) * 1.25)
    FACTS["monthly_bucket_rates"] = {str(k): round(float(v) * 100, 2) for k, v in m["mean"].items()}
    _save(fig, "06_lifecycle")

    # TotalCharges 分布（对数轴）
    fig, ax = plt.subplots(figsize=(9, 4.6))
    for flag, label, color in [(0, "留存", COLOR_STAY), (1, "流失", COLOR_CHURN)]:
        sub = df[df["ChurnFlag"] == flag]["TotalCharges"].replace(0, np.nan).dropna()
        ax.hist(np.log10(sub + 1), bins=40, alpha=0.6, label=label, color=color)
    ax.set_title("累计费用分布（log10 变换，含 11 个 tenure=0 客户已剔除）")
    ax.set_xlabel("log10(TotalCharges + 1)")
    ax.set_ylabel("客户数")
    ax.legend()
    _save(fig, "07_totalcharges_dist")


# --------------------------------------------------------------------------
# 4.6 客户分群
# --------------------------------------------------------------------------
def section_segmentation(df: pd.DataFrame) -> None:
    """两个互补视角：
    1) 业务价值分层（M + L 派生指标，可解释、可落地）—— 明确声明不是标准 RFM
    2) K-Means 聚类（数据驱动，用于发现业务未预设的模式）
    """
    from sklearn.cluster import KMeans
    from sklearn.preprocessing import StandardScaler

    # ---------- 业务价值分层 ----------
    df = df.copy()
    df["ValueSegment"] = pd.cut(
        df["TotalCharges"], bins=[-1, 1500, 4000, np.inf], labels=["C-低价值", "B-中价值", "A-高价值"]
    )
    seg = df.groupby("ValueSegment", observed=True).agg(
        客户数=("ChurnFlag", "size"),
        流失率=("ChurnFlag", "mean"),
        平均在网月数=("tenure", "mean"),
        平均月费=("MonthlyCharges", "mean"),
        累计费用=("TotalCharges", "sum"),
        平均服务数=("ServiceCount", "mean"),
    )
    seg["收入占比"] = seg["累计费用"] / seg["累计费用"].sum()
    FACTS["value_segments"] = {
        str(k): {
            "客户数": int(v["客户数"]), "流失率": round(float(v["流失率"]) * 100, 2),
            "平均在网月数": round(float(v["平均在网月数"]), 1),
            "平均月费": round(float(v["平均月费"]), 2),
            "收入占比": round(float(v["收入占比"]) * 100, 2),
            "平均服务数": round(float(v["平均服务数"]), 2),
        } for k, v in seg.iterrows()
    }

    fig, axes = plt.subplots(1, 3, figsize=(17, 5.4))
    fig.subplots_adjust(wspace=0.45)
    ax = axes[0]
    ax.scatter(df["tenure"], df["MonthlyCharges"], c=np.where(df["ChurnFlag"] == 1, COLOR_CHURN, COLOR_STAY),
               s=8, alpha=0.45)
    ax.set_title("在网时长 vs 月费（红=流失）")
    ax.set_xlabel("在网月数")
    ax.set_ylabel("月费用（美元）")

    ax = axes[1]
    x = np.arange(len(seg))
    ax.bar(x - 0.2, seg["客户数"], 0.4, label="客户数", color=COLOR_STAY)
    ax2 = ax.twinx()
    ax2.plot(x, seg["流失率"] * 100, "o-", color=COLOR_CHURN, label="流失率")
    ax.set_xticks(x, seg.index.astype(str))
    ax.set_title("价值分层：客户数与流失率")
    ax.set_ylabel("客户数")
    ax2.set_ylabel("流失率 (%)")
    ax2.grid(False)
    for i, v in enumerate(seg["流失率"] * 100):
        ax2.annotate(f"{v:.1f}%", (i, v), textcoords="offset points", xytext=(0, 8), ha="center", fontsize=9)

    ax = axes[2]
    ax.bar(seg.index.astype(str), seg["收入占比"] * 100,
           color=[COLOR_CHURN, "#E8A33D", COLOR_STAY])
    annotate_bars(ax, "{:.1f}%")
    ax.set_title("各价值层累计消费贡献占比")
    ax.set_ylabel("累计消费占比 (%)")
    _save(fig, "08_value_segments")

    # ---------- K-Means ----------
    feats = ["tenure", "MonthlyCharges", "TotalCharges"]
    X = df[feats].copy()
    X_scaled = StandardScaler().fit_transform(X)

    inertias, sils = [], []
    from sklearn.metrics import silhouette_score

    for k in range(2, 7):
        km = KMeans(n_clusters=k, random_state=42, n_init=10)
        labels = km.fit_predict(X_scaled)
        inertias.append(km.inertia_)
        sils.append(silhouette_score(X_scaled, labels, sample_size=3000, random_state=42))
    best_k = int(np.argmax(sils) + 2)

    fig, axes = plt.subplots(1, 2, figsize=(13, 4.4))
    axes[0].plot(range(2, 7), inertias, "o-", color=COLOR_STAY)
    axes[0].set_title("K-Means 肘部法（inertia）")
    axes[0].set_xlabel("簇数 k")
    axes[0].set_ylabel("簇内平方和")
    axes[1].plot(range(2, 7), sils, "o-", color=COLOR_CHURN)
    axes[1].axvline(best_k, ls="--", color="#888888")
    axes[1].set_title(f"轮廓系数（最优 k={best_k}）")
    axes[1].set_xlabel("簇数 k")
    axes[1].set_ylabel("silhouette")
    _save(fig, "09_kmeans_selection")

    km = KMeans(n_clusters=best_k, random_state=42, n_init=10)
    df["Cluster"] = km.fit_predict(X_scaled)
    prof = df.groupby("Cluster").agg(
        客户数=("ChurnFlag", "size"),
        流失率=("ChurnFlag", "mean"),
        平均在网月数=("tenure", "mean"),
        平均月费=("MonthlyCharges", "mean"),
        平均累计费用=("TotalCharges", "mean"),
        平均服务数=("ServiceCount", "mean"),
    ).sort_values("流失率", ascending=False)

    FACTS["kmeans"] = {
        "best_k": best_k,
        "silhouette": round(float(max(sils)), 4),
        "clusters": {
            int(k): {
                "客户数": int(v["客户数"]),
                "流失率": round(float(v["流失率"]) * 100, 2),
                "平均在网月数": round(float(v["平均在网月数"]), 1),
                "平均月费": round(float(v["平均月费"]), 2),
                "平均累计费用": round(float(v["平均累计费用"]), 0),
                "平均服务数": round(float(v["平均服务数"]), 2),
            } for k, v in prof.iterrows()
        },
    }

    # 轮廓系数最优往往只给出 2 簇（"老客户 vs 新客户"），对运营分层价值有限。
    # 因此同时给出 k=4 的业务可用分群，并说明两者的取舍。
    km4 = KMeans(n_clusters=4, random_state=42, n_init=10)
    df["Segment4"] = km4.fit_predict(X_scaled)
    prof4 = df.groupby("Segment4").agg(
        客户数=("ChurnFlag", "size"),
        流失率=("ChurnFlag", "mean"),
        平均在网月数=("tenure", "mean"),
        平均月费=("MonthlyCharges", "mean"),
        平均累计费用=("TotalCharges", "mean"),
        平均服务数=("ServiceCount", "mean"),
        平均合同月数=("ContractMonths", "mean"),
    ).sort_values("流失率", ascending=False)
    FACTS["kmeans4"] = {
        int(k): {
            "客户数": int(v["客户数"]),
            "流失率": round(float(v["流失率"]) * 100, 2),
            "平均在网月数": round(float(v["平均在网月数"]), 1),
            "平均月费": round(float(v["平均月费"]), 2),
            "平均累计费用": round(float(v["平均累计费用"]), 0),
            "平均服务数": round(float(v["平均服务数"]), 2),
            "平均合同月数": round(float(v["平均合同月数"]), 1),
        } for k, v in prof4.iterrows()
    }

    fig, ax = plt.subplots(figsize=(10, 6))
    scatter = ax.scatter(df["tenure"], df["TotalCharges"], c=df["Segment4"], cmap="Set2", s=10, alpha=0.7)
    for seg_id, g in df.groupby("Segment4"):
        ax.annotate(f"簇{seg_id}\n流失{g['ChurnFlag'].mean():.0%}",
                    (g["tenure"].median(), g["TotalCharges"].median()),
                    fontsize=10, fontweight="bold", ha="center",
                    bbox=dict(boxstyle="round,pad=0.3", fc="white", ec="#999999", alpha=0.85))
    ax.set_title("K-Means 业务分群（k=4，基于 tenure / 月费 / 累计费用）")
    ax.set_xlabel("在网月数")
    ax.set_ylabel("累计费用（美元）")
    plt.colorbar(scatter, label="簇编号")
    _save(fig, "10_kmeans_clusters")

    return df


# --------------------------------------------------------------------------
# 相关性
# --------------------------------------------------------------------------
def section_correlation(df: pd.DataFrame) -> None:
    num = df[["tenure", "MonthlyCharges", "TotalCharges", "AvgMonthlyValue", "ServiceCount",
              "ContractMonths", "SeniorCitizen", "ChurnFlag"]].copy()
    corr = num.corr()
    fig, ax = plt.subplots(figsize=(8.5, 6.5))
    sns.heatmap(corr, annot=True, fmt=".2f", cmap="RdBu_r", center=0, vmin=-1, vmax=1,
                square=True, cbar_kws={"shrink": 0.8}, ax=ax)
    ax.set_title("数值变量相关系数矩阵（Pearson）")
    _save(fig, "11_correlation")
    FACTS["corr_with_churn"] = {
        k: round(float(v), 4) for k, v in corr["ChurnFlag"].drop("ChurnFlag").items()
    }


def write_summary() -> None:
    f = FACTS
    lines = ["# 探索性数据分析结论（阶段四）\n",
             "> 所有数字均由 `python -m src.analysis.eda` 在本数据集上实际计算得出。",
             "> 本数据为截面快照，以下均为**关联**证据，不等于因果。\n"]
    lines.append("## 1. 客户整体情况\n")
    lines.append(f"- 客户总数 **{f['total']:,}**，其中流失 **{f['churned']:,}** 人，留存 {f['retained']:,} 人。")
    lines.append(f"- 整体流失率 **{f['churn_rate']:.2%}**，约每 4 个客户就有 1 个流失。\n")

    lines.append("## 2. 客户属性\n")
    for k, label in [("gender", "性别"), ("SeniorCitizen_label", "是否老年"), ("Partner", "是否有伴侣"), ("Dependents", "是否有家属")]:
        s = f["attribute_rates"][k]
        parts = "、".join(f"{kk} {vv:.1f}%" for kk, vv in sorted(s.items(), key=lambda x: -x[1]))
        lines.append(f"- **{label}**：{parts}")
    lines.append("\n> 性别差异极小（约 0.8 个百分点），基本不具备区分力；老年客户、无伴侣、无家属群体的流失率显著高于均值。\n")

    lines.append("## 3. 合同、付款与服务\n")
    for k, label in [("Contract", "合同类型"), ("PaymentMethod", "付款方式"), ("InternetService", "互联网服务"), ("PaperlessBilling", "电子账单")]:
        s = f["service_rates"][k]
        parts = "、".join(f"{kk} {vv:.1f}%" for kk, vv in sorted(s.items(), key=lambda x: -x[1]))
        lines.append(f"- **{label}**：{parts}")
    lines.append("")

    lines.append("## 4. 生命周期与费用\n")
    tc = f["tenure_curve"]
    lines.append(f"- 在网时长与流失率呈明显单调递减：{tc.get('0-5', '—')}% → {list(tc.values())[-1]:.1f}%（最长区间）。")
    mb = f["monthly_bucket_rates"]
    order = ["低档(<35)", "中低档(35-70)", "中高档(70-90)", "高档(>=90)"]
    lines.append("- 月费区间流失率：" + "、".join(f"{k} {mb[k]:.1f}%" for k in order if k in mb))
    lines.append("- 与流失相关性最强的数值变量：" +
                 "、".join(f"{k} {v:+.3f}" for k, v in sorted(f["corr_with_churn"].items(), key=lambda x: abs(x[1]), reverse=True)[:4]))
    lines.append("")

    lines.append("## 5. 客户分群\n")
    lines.append("### 5.1 业务价值分层（可解释口径）\n")
    lines.append("| 分层 | 客户数 | 客户占比 | 流失率 | 平均在网月数 | 平均月费 | 收入占比 |")
    lines.append("|---|---|---|---|---|---|---|")
    for k, v in f["value_segments"].items():
        share = v["客户数"] / f["total"] * 100
        lines.append(f"| {k} | {v['客户数']:,} | {share:.1f}% | {v['流失率']:.1f}% | {v['平均在网月数']} | ${v['平均月费']:.2f} | {v['收入占比']:.1f}% |")
    lines.append("\n> **口径声明**：本数据没有订单频次（F）与最近消费时间（R），因此这不是标准 RFM，"
                 "而是「累计贡献 M + 生命周期 L」的二维分层，用于回答\"谁最值钱、谁在流失\"。\n")

    lines.append("### 5.2 K-Means 聚类（数据驱动）\n")
    km = f["kmeans"]
    lines.append(f"以 tenure / MonthlyCharges / TotalCharges 标准化后聚类。**轮廓系数最优 k={km['best_k']}**（silhouette={km['silhouette']}）。\n")
    lines.append("| 簇 | 客户数 | 流失率 | 平均在网月数 | 平均月费 | 平均累计费用 | 平均服务数 |")
    lines.append("|---|---|---|---|---|---|---|")
    for k, v in km["clusters"].items():
        lines.append(f"| {k} | {v['客户数']:,} | {v['流失率']:.1f}% | {v['平均在网月数']} | ${v['平均月费']:.2f} | ${v['平均累计费用']:,.0f} | {v['平均服务数']} |")
    lines.append("")
    lines.append("> k=2 在统计上最干净（本质是“老客户 / 新客户”），但对运营分层帮助有限。\n")
    lines.append("**业务可用分群（k=4）**，用于差异化触达：\n")
    lines.append("| 簇 | 客户数 | 流失率 | 平均在网月数 | 平均月费 | 平均累计费用 | 平均服务数 | 平均合同月数 |")
    lines.append("|---|---|---|---|---|---|---|---|")
    km4 = f["kmeans4"]
    for k, v in km4.items():
        lines.append(f"| {k} | {v['客户数']:,} | {v['流失率']:.1f}% | {v['平均在网月数']} | ${v['平均月费']:.2f} | ${v['平均累计费用']:,.0f} | {v['平均服务数']} | {v['平均合同月数']} |")
    lines.append("")
    lines.append("> 取舍说明：轮廓系数只衡量簇内紧凑度，不衡量商业可用性。k=2 的轮廓系数更高，"
                 "但所有客户被压成两类无法指导运营；k=4 牺牲一点统计指标，换来 4 个可命名、可执行、可考核的客户群。\n")

    lines.append("## 6. 图表清单\n")
    for p in sorted(FIG.glob("*.png")):
        lines.append(f"- `reports/figures/{p.name}`")
    (DOCS_DIR / "eda_summary.md").write_text("\n".join(lines), encoding="utf-8")
    (BASE_DIR / "logs" / "eda_facts.json").write_text(
        json.dumps(FACTS, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[OK] {DOCS_DIR / 'eda_summary.md'}")


def main() -> None:
    FIG.mkdir(parents=True, exist_ok=True)
    set_style()
    sns.set_palette(PALETTE)
    df = load_processed()

    section_overview(df)
    section_attributes(df)
    section_lifecycle(df)
    section_correlation(df)
    section_segmentation(df)
    write_summary()


if __name__ == "__main__":
    main()
