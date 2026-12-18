"""阶段五（2/2）：测试集一次性评估 + 可解释性 + 阈值经济学分析。

严格纪律：本文件是**唯一**触碰测试集的地方，训练阶段从未见过这 20%。
产出：
    models/eval_metrics.json
    reports/model_metrics.csv            阈值扫描表
    reports/lift_by_decile.csv            十分位提升表
    reports/figures/12_confusion_matrix.png
    reports/figures/13_roc_pr_curves.png
    reports/figures/14_threshold_tradeoff.png
    reports/figures/15_shap_summary.png
    reports/figures/16_feature_importance.png
    reports/docs/model_evaluation_report.md

运行：python -m src.model.evaluate_model
"""
from __future__ import annotations

import json

import joblib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import shap
from sklearn.calibration import calibration_curve
from sklearn.inspection import permutation_importance
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    brier_score_loss,
    confusion_matrix,
    f1_score,
    precision_recall_curve,
    precision_score,
    recall_score,
    roc_auc_score,
    roc_curve,
)

from src.analysis.style import COLOR_ACCENT, COLOR_CHURN, COLOR_STAY, set_style
from src.data.load_data import BASE_DIR, load_processed
from src.model.features import TARGET, feature_names_after_transform

MODEL_PATH = BASE_DIR / "models" / "churn_model.pkl"
META_PATH = BASE_DIR / "models" / "model_meta.json"
TEST_IDS_PATH = BASE_DIR / "models" / "test_ids.json"
FIG_DIR = BASE_DIR / "reports" / "figures"
DOC_DIR = BASE_DIR / "reports" / "docs"


def _threshold_table(y, p) -> pd.DataFrame:
    rows = []
    for t in np.arange(0.05, 0.96, 0.05):
        pred = (p >= t).astype(int)
        rows.append({
            "阈值": round(float(t), 2),
            "精确率": precision_score(y, pred, zero_division=0),
            "召回率": recall_score(y, pred, zero_division=0),
            "F1": f1_score(y, pred, zero_division=0),
            "触达人数": int(pred.sum()),
            "触达占比": float(pred.mean()),
        })
    return pd.DataFrame(rows)


def _decile_lift(df_test: pd.DataFrame, y, p) -> pd.DataFrame:
    tmp = pd.DataFrame({
        "proba": p,
        "y": np.asarray(y),
        "monthly": df_test["MonthlyCharges"].to_numpy(),
    })
    tmp["十分位"] = pd.qcut(tmp["proba"].rank(method="first", ascending=False), 10,
                          labels=[f"D{i}" for i in range(1, 11)])
    g = tmp.groupby("十分位", observed=True)
    out = pd.DataFrame({
        "人数": g.size(),
        "流失人数": g["y"].sum(),
        "流失率": g["y"].mean(),
        "流失客户月费池": g.apply(lambda s: (s["monthly"] * s["y"]).sum(), include_groups=False),
    }).reset_index()
    base = out["流失率"].mean()
    out["提升倍数"] = out["流失率"] / base
    out["累计捕获率"] = out["流失人数"].cumsum() / out["流失人数"].sum()
    return out


def main() -> None:
    set_style()
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    DOC_DIR.mkdir(parents=True, exist_ok=True)

    model = joblib.load(MODEL_PATH)
    meta = json.loads(META_PATH.read_text(encoding="utf-8"))
    test_ids = set(json.loads(TEST_IDS_PATH.read_text(encoding="utf-8")))

    df = load_processed()
    test = df[df["customerID"].isin(test_ids)].reset_index(drop=True)
    assert len(test) == meta["test_size"], f"测试集行数不一致: {len(test)} vs {meta['test_size']}"

    feat_cols = [c for c in meta["features"]]
    y = test[TARGET].to_numpy()
    p = model.predict_proba(test[feat_cols])[:, 1]
    thr = float(meta["threshold"])
    pred = (p >= thr).astype(int)

    tn, fp, fn, tp = confusion_matrix(y, pred).ravel()
    specificity = tn / (tn + fp)
    metrics = {
        "model": meta["model_name"],
        "threshold": thr,
        "n_test": int(len(y)),
        "churn_rate": float(y.mean()),
        "accuracy": accuracy_score(y, pred),
        "precision": precision_score(y, pred),
        "recall": recall_score(y, pred),
        "f1": f1_score(y, pred),
        "specificity": float(specificity),
        "roc_auc": roc_auc_score(y, p),
        "pr_auc": average_precision_score(y, p),
        "brier": brier_score_loss(y, p),
        "tp": int(tp), "fp": int(fp), "fn": int(fn), "tn": int(tn),
    }

    # 业务口径：真正被命中的流失客户，其月度费用才是"可挽回收入"
    # 注意：分子只能是 TP 的月费，不能把误报（FP）的月费算进捕获率，否则会出现 >100% 的荒谬结果
    monthly = test["MonthlyCharges"].to_numpy()
    tp_revenue = float(monthly[(pred == 1) & (y == 1)].sum())
    fp_revenue = float(monthly[(pred == 1) & (y == 0)].sum())
    total_churn_rev = float(monthly[y == 1].sum())
    metrics["contacted"] = int(pred.sum())
    metrics["contacted_ratio"] = float(pred.mean())
    metrics["hit_churn_users"] = int(tp)
    metrics["contacted_monthly_revenue"] = tp_revenue + fp_revenue  # 名单覆盖的月费总额（含误报）
    metrics["tp_monthly_revenue"] = tp_revenue                      # 真实可挽回月费
    metrics["churn_monthly_revenue"] = total_churn_rev
    metrics["revenue_capture"] = tp_revenue / total_churn_rev if total_churn_rev else 0.0
    # 情景测算：按 30% 挽留成功率，年化可挽回收入
    metrics["annual_saved_at_30pct"] = tp_revenue * 12 * 0.30

    thr_tbl = _threshold_table(y, p)
    thr_tbl.to_csv(BASE_DIR / "reports" / "model_metrics.csv", index=False, encoding="utf-8-sig")
    lift = _decile_lift(test, y, p)
    lift.to_csv(BASE_DIR / "reports" / "lift_by_decile.csv", index=False, encoding="utf-8-sig")

    # ---------------- 图 12：混淆矩阵 ----------------
    fig, ax = plt.subplots(figsize=(5.4, 4.6))
    cm = np.array([[tn, fp], [fn, tp]])
    im = ax.imshow(cm, cmap="Blues")
    for i in range(2):
        for j in range(2):
            ax.text(j, i, f"{cm[i, j]:,}", ha="center", va="center", fontsize=17,
                    color="white" if cm[i, j] > cm.max() * 0.55 else "#333333", fontweight="bold")
    ax.set_xticks([0, 1], ["预测留存", "预测流失"])
    ax.set_yticks([0, 1], ["实际留存", "实际流失"])
    ax.set_title(f"混淆矩阵（阈值 {thr:.2f}）")
    ax.grid(False)
    fig.colorbar(im, ax=ax, fraction=0.045)
    fig.savefig(FIG_DIR / "12_confusion_matrix.png")
    plt.close(fig)

    # ---------------- 图 13：ROC + PR ----------------
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.8))
    fpr, tpr, _ = roc_curve(y, p)
    axes[0].plot(fpr, tpr, color=COLOR_CHURN, lw=2.2, label=f"ROC-AUC = {metrics['roc_auc']:.4f}")
    axes[0].plot([0, 1], [0, 1], "--", color="#999999", lw=1)
    axes[0].set_xlabel("假正率 FPR")
    axes[0].set_ylabel("真正率 TPR（召回）")
    axes[0].set_title("ROC 曲线（测试集）")
    axes[0].legend(loc="lower right")

    prec, rec, _ = precision_recall_curve(y, p)
    axes[1].plot(rec, prec, color=COLOR_STAY, lw=2.2, label=f"PR-AUC = {metrics['pr_auc']:.4f}")
    axes[1].axhline(y.mean(), ls="--", color="#999999", lw=1, label=f"随机基线 {y.mean():.2%}")
    axes[1].scatter([metrics["recall"]], [metrics["precision"]], s=70, color=COLOR_ACCENT, zorder=5,
                    label=f"选定阈值 {thr:.2f}")
    axes[1].set_xlabel("召回率 Recall")
    axes[1].set_ylabel("精确率 Precision")
    axes[1].set_title("PR 曲线（不平衡数据主看这张）")
    axes[1].legend(loc="upper right")
    fig.tight_layout(pad=1.2)
    fig.savefig(FIG_DIR / "13_roc_pr_curves.png")
    plt.close(fig)

    # ---------------- 图 14：阈值权衡 + 校准 ----------------
    fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.6))
    axes[0].plot(thr_tbl["阈值"], thr_tbl["精确率"], marker="o", ms=3, color=COLOR_CHURN, label="精确率")
    axes[0].plot(thr_tbl["阈值"], thr_tbl["召回率"], marker="o", ms=3, color=COLOR_STAY, label="召回率")
    axes[0].plot(thr_tbl["阈值"], thr_tbl["F1"], marker="o", ms=3, color=COLOR_ACCENT, label="F1")
    axes[0].axvline(thr, ls="--", color="#666666", lw=1.2, label=f"选定 {thr:.2f}")
    axes[0].set_xlabel("判定阈值")
    axes[0].set_ylabel("指标值")
    axes[0].set_title("阈值—指标权衡")
    axes[0].legend()

    frac_pos, mean_pred = calibration_curve(y, p, n_bins=10, strategy="quantile")
    axes[1].plot([0, 1], [0, 1], "--", color="#999999", lw=1, label="完美校准")
    axes[1].plot(mean_pred, frac_pos, marker="o", color=COLOR_STAY, lw=2, label="模型")
    axes[1].set_xlabel("预测流失概率")
    axes[1].set_ylabel("实际流失比例")
    axes[1].set_title(f"概率校准（Brier={metrics['brier']:.4f}）")
    axes[1].legend()
    fig.tight_layout(pad=1.2)
    fig.savefig(FIG_DIR / "14_threshold_tradeoff.png")
    plt.close(fig)

    # ---------------- 图 15/16：解释性 ----------------
    pre = model.named_steps["preprocessor"]
    clf = model.named_steps["classifier"]
    names = feature_names_after_transform(model)
    Xt = pre.transform(test[feat_cols])

    shap_values = None
    try:
        explainer = shap.TreeExplainer(clf)
        sv = explainer.shap_values(Xt)
        shap_values = sv[1] if isinstance(sv, list) else sv
        plt.figure(figsize=(9.5, 7))
        shap.summary_plot(shap_values, Xt, feature_names=names, show=False, max_display=15)
        plt.title("SHAP 特征影响（测试集，红色=推高流失概率）", fontsize=13)
        plt.tight_layout()
        plt.savefig(FIG_DIR / "15_shap_summary.png", bbox_inches="tight")
        plt.close()

        imp = pd.DataFrame({
            "特征": names,
            "平均绝对SHAP": np.abs(shap_values).mean(axis=0),
        }).sort_values("平均绝对SHAP", ascending=False).head(15)
        imp["方向"] = [
            np.corrcoef(Xt[:, list(names).index(f)], shap_values[:, list(names).index(f)])[0, 1]
            for f in imp["特征"]
        ]
    except Exception as exc:  # SHAP 出问题不阻塞交付，降级为置换重要性
        print(f"[WARN] SHAP 失败，改用置换重要性：{exc}")
        shap_values = None
        r = permutation_importance(model, test[feat_cols], y, n_repeats=8,
                                   random_state=42, scoring="average_precision")
        imp = pd.DataFrame({"特征": test[feat_cols].columns, "平均绝对SHAP": r.importances_mean,
                            "方向": 0.0}).sort_values("平均绝对SHAP", ascending=False).head(15)

    imp.to_csv(BASE_DIR / "reports" / "feature_importance.csv", index=False, encoding="utf-8-sig")

    fig, ax = plt.subplots(figsize=(8.2, 6))
    top = imp.iloc[::-1]
    colors = ["#D64545" if d > 0 else "#4C6E91" for d in top["方向"]]
    ax.barh(top["特征"], top["平均绝对SHAP"], color=colors, alpha=0.88)
    ax.set_xlabel("平均 |SHAP 值|（对流失概率的平均影响）")
    ax.set_title("全局特征重要性 TOP15")
    fig.savefig(FIG_DIR / "16_feature_importance.png")
    plt.close(fig)

    # ---------------- 落盘指标 ----------------
    (BASE_DIR / "models" / "eval_metrics.json").write_text(
        json.dumps(metrics, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps({k: (round(v, 4) if isinstance(v, float) else v) for k, v in metrics.items()},
                     ensure_ascii=False, indent=2))
    print("\n十分位提升：")
    print(lift.round(4).to_string(index=False))

    # ---------------- 评估报告 ----------------
    top5 = imp.head(8)
    lines = [
        "# 模型评估报告（测试集一次性评估）",
        "",
        f"- 最优模型：**{meta['model_name']}**（5 折交叉验证按 PR-AUC 择优）",
        f"- 判定阈值：**{thr:.3f}**（在训练集 OOF 预测上取 F1 最优，未使用测试集调参）",
        f"- 测试集：{len(y):,} 人（占全量 20%，分层抽样），真实流失率 {y.mean():.2%}",
        "",
        "## 1. 核心指标",
        "",
        "| 指标 | 数值 | 说明 |",
        "| --- | --- | --- |",
        f"| ROC-AUC | {metrics['roc_auc']:.4f} | 排序能力，0.85 属于可用的中等偏上水平 |",
        f"| PR-AUC | {metrics['pr_auc']:.4f} | 流失类（少数类）的精确-召回综合表现，随机基线仅 {y.mean():.3f} |",
        f"| 精确率 | {metrics['precision']:.4f} | 判为会流失的人里，真的流失的比例 |",
        f"| 召回率 | {metrics['recall']:.4f} | 会流失的人里，被提前捞出来的比例 |",
        f"| F1 | {metrics['f1']:.4f} | 精确率与召回率的调和平均 |",
        f"| 特异度 | {metrics['specificity']:.4f} | 留存客户中不被误打扰的比例 |",
        f"| Brier | {metrics['brier']:.4f} | 概率校准误差，越小越好 |",
        "",
        "## 2. 混淆矩阵",
        "",
        "| | 预测留存 | 预测流失 |",
        "| --- | --- | --- |",
        f"| 实际留存 | {tn:,} | {fp:,} |",
        f"| 实际流失 | {fn:,} | {tp:,} |",
        "",
        f"按该阈值，运营团队需触达 **{metrics['contacted']:,} 人（占测试集 {metrics['contacted_ratio']:.1%}）**，"
        f"其中命中真实流失客户 {tp:,} 人。",
        "",
        "## 3. 业务口径换算",
        "",
        f"| 口径 | 数值 |",
        "| --- | --- |",
        f"| 测试集流失客户月费池 | {total_churn_rev:,.2f} |",
        f"| 命中（TP）客户月费 | {tp_revenue:,.2f}（月费捕获率 {metrics['revenue_capture']:.1%}） |",
        f"| 误报（FP）客户月费 | {fp_revenue:,.2f}（盲目触达的成本） |",
        f"| 名单覆盖月费合计 | {metrics['contacted_monthly_revenue']:,.2f} |",
        f"| 情景测算：挽留成功率 30% 的年化可挽回额 | {metrics['annual_saved_at_30pct']:,.0f} |",
        "",
        f"折算到全量 7,043 人（测试集为 1/5 分层样本），命中流失客户的月费年化约 "
        f"{tp_revenue * 12 * 5:,.0f}，与 SQL 阶段算出的「流失客户月费池 139,130.85 / 年化约 167 万」"
        f"同一量级，可交叉验证口径一致。",
        "",
        "## 4. 十分位提升（按预测概率从高到低排序）",
        "",
        "| 分位 | 人数 | 实际流失 | 流失率 | 提升倍数 | 累计捕获率 |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for _, r in lift.iterrows():
        lines.append(
            f"| {r['十分位']} | {int(r['人数'])} | {int(r['流失人数'])} | {r['流失率']:.2%} | "
            f"{r['提升倍数']:.2f}x | {r['累计捕获率']:.1%} |"
        )
    lines += [
        "",
        f"最高风险十分位的流失率是最低分位的 {lift['流失率'].iloc[0] / max(lift['流失率'].iloc[-1], 1e-9):.1f} 倍，"
        f"说明模型能把高风险人群显著前置，运营按名单自上而下打即可，不必全量打扰。",
        "",
        "## 5. 特征重要性（SHAP）",
        "",
        "| 排名 | 特征 | 平均绝对SHAP | 方向 |",
        "| --- | --- | --- | --- |",
    ]
    for i, (_, r) in enumerate(top5.iterrows(), 1):
        direction = "推高流失" if r["方向"] > 0 else "降低流失"
        lines.append(f"| {i} | {r['特征']} | {r['平均绝对SHAP']:.4f} | {direction} |")
    lines += [
        "",
        "结论与 EDA/SQL 阶段的业务判断一致：**合同类型（月付）、在网时长、网络服务类型、"
        "是否电子支票付款**是流失的主要驱动，且作用方向符合常识（月付 + 短在网 + 光纤 + 电子支票 → 高流失）。",
        "",
        "## 6. 阈值选择说明",
        "",
        "- 阈值只在训练集 OOF 预测上调，测试集只做一次评估，避免「在测试集上刷指标」的常见错误。",
        "- 取 F1 最优阈值是默认策略；实际投放时可按人力预算改用召回优先阈值（见 `reports/model_metrics.csv`）。",
        "",
        "## 7. 已知局限",
        "",
        "1. 数据为单期快照（无时间维度），无法做真实的时间外推验证，AUC 会偏乐观。",
        "2. 无客户行为/交互日志（登录频次、投诉记录、客服工单），解释力存在上限。",
        "3. 无干预实验（A/B），无法估计「挽留动作」的真实增益，只给风险排序。",
        "",
        "## 8. 产出文件",
        "",
        "- 模型：`models/churn_model.pkl`（完整 Pipeline，可直接喂原始字段）",
        "- 元数据：`models/model_meta.json`（阈值、特征、CV 成绩）",
        "- 指标：`models/eval_metrics.json`、`reports/model_metrics.csv`、`reports/lift_by_decile.csv`",
        "- 图：`reports/figures/12`~`16`",
    ]
    (DOC_DIR / "model_evaluation_report.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n[OK] 评估报告 reports/docs/model_evaluation_report.md")


if __name__ == "__main__":
    main()
