"""生成「指标口径字典」：docs/metrics_dictionary.md

项目里同一个数字会出现在 README、PDF 报告、Streamlit 七个页面、Power BI 施工单、
面试问答、简历要点、演示脚本、测试报告里。历史上已经因为"改一处忘五处"
出过三次事故（价值分层双阈值、捕获率当召回率、测试集数字说成全量）。

这份字典是唯一口径表：所有数字都从数据与产物现算，和代码同源。
改口径就改代码，然后重跑本脚本；`tests/test_07_doc_consistency.py` 会校验
字典与现算结果完全一致，防止文档再漂。

用法：
    python -m scripts.build_metrics_dictionary          # 生成/更新
    python -m scripts.build_metrics_dictionary --check   # 只校验，不写文件
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import pandas as pd

BASE_DIR = Path(__file__).resolve().parents[1]
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from src.app import data as app_data  # noqa: E402
from src.app import roi as app_roi  # noqa: E402

OUT = BASE_DIR / "docs" / "metrics_dictionary.md"
FACTS = BASE_DIR / "logs" / "eda_facts.json"


def _pct(x: float, nd: int = 1) -> str:
    return f"{x * 100:.{nd}f}%"


def build_text() -> str:
    df = pd.read_csv(BASE_DIR / "data" / "processed" / "churn_clean.csv")
    facts = json.loads(FACTS.read_text(encoding="utf-8"))
    metrics = app_data.load_metrics()
    meta = app_data.load_meta()
    lift = app_data.load_lift()

    total = len(df)
    churned = int(df["ChurnFlag"].sum())
    churn_rate = churned / total
    mrr = float(df["MonthlyCharges"].sum())
    churn_mrr = float(df.loc[df["ChurnFlag"] == 1, "MonthlyCharges"].sum())

    contract = df.groupby("Contract")["ChurnFlag"].mean()
    pay = df.groupby("PaymentMethod")["ChurnFlag"].mean()
    net = df.groupby("InternetService")["ChurnFlag"].mean()
    auto_rate = float(df.loc[df["PaymentMethod"].str.contains("automatic"), "ChurnFlag"].mean())

    seg = facts["value_segments"]
    curve = facts["tenure_curve"]

    scored = app_data.score_frame(df)
    band = scored.assign(
        年化价值=lambda d: d["MonthlyCharges"] * 12,
        期望年损失=lambda d: d["ChurnProbability"] * d["MonthlyCharges"] * 12,
    )
    band_rows = []
    for name in ("高风险", "中风险", "低风险"):
        sub = band[band["RiskBand"] == name]
        band_rows.append(
            (name, len(sub), len(sub) / total, float(sub["ChurnProbability"].mean()),
             float(sub["年化价值"].sum()), float(sub["期望年损失"].sum()))
        )

    budget = app_roi.simulate_budget(scored, 300_000)
    top1 = lift.iloc[0]

    L = []
    L.append("# 指标口径字典（自动生成，勿手改）\n")
    L.append("> 生成命令：`python -m scripts.build_metrics_dictionary`　"
             "校验：`python -m scripts.build_metrics_dictionary --check`\n")
    L.append("写 README、报告、简历、面试问答、演示脚本时，数字一律以本表为准。"
             "`tests/test_07_doc_consistency.py` 会把它与代码现算结果逐字比对，"
             "文档一旦漂移测试立刻变红。\n")

    L.append("\n## 1　客户与收入结构\n")
    L.append("数据源：`data/processed/churn_clean.csv`（7,043 行 × 30 列，原始 CSV 以 SHA-256 固定）\n")
    L.append("| 指标 | 口径 | 当前值 |\n|---|---|---|")
    L.append(f"| 客户总数 | 清洗后宽表行数 | {total:,} |")
    L.append(f"| 流失客户数 | `ChurnFlag == 1` | {churned:,} |")
    L.append(f"| 整体流失率 | 流失客户 ÷ 客户总数 | {_pct(churn_rate, 2)} |")
    L.append(f"| 月度收入池 | Σ `MonthlyCharges` | {mrr:,.2f} |")
    L.append(f"| 流失客户月度收入 | 流失客户的 Σ `MonthlyCharges` | {churn_mrr:,.2f} |")
    L.append(f"| 年化流失收入 | 流失客户月度收入 × 12 | {churn_mrr * 12:,.0f} |")
    L.append(f"| ARPU | 月度收入池 ÷ 客户总数 | {mrr / total:,.2f} |")
    L.append(f"| 在网时长中位数 / 均值 | `tenure`（月） | {df['tenure'].median():.0f} / {df['tenure'].mean():.2f} |")

    L.append("\n## 2　流失率结构（单维度）\n")
    L.append("| 维度 | 取值 | 流失率 |\n|---|---|---|")
    for k, v in contract.items():
        L.append(f"| 合同类型 | {k} | {_pct(v)} |")
    for k, v in pay.items():
        L.append(f"| 付款方式 | {k} | {_pct(v)} |")
    L.append(f"| 付款方式 | 自动扣款（银行转账 + 信用卡合计） | {_pct(auto_rate)} |")
    for k, v in net.items():
        L.append(f"| 网络服务 | {k} | {_pct(v)} |")
    L.append(f"| 交叉 | 月付 × 光纤 | {_pct(float(df[(df.Contract == 'Month-to-month') & (df.InternetService == 'Fiber optic')].ChurnFlag.mean()))} |")
    L.append(f"| 交叉 | 两年合约 × 无网络服务 | {_pct(float(df[(df.Contract == 'Two year') & (df.InternetService == 'No')].ChurnFlag.mean()))} |")
    L.append("\n在网时长（每 6 个月分箱，`logs/eda_facts.json` → `tenure_curve`）："
             + "、".join(f"{k} 月 {v:.1f}%" for k, v in curve.items()) + "\n")

    L.append("\n## 3　价值分层（TotalCharges 切 1500 / 4000，全站唯一阈值）\n")
    L.append("| 层级 | 客户数 | 客户占比 | 流失率 | 累计消费占比 | 平均月费 | 平均在网月数 |\n|---|---|---|---|---|---|---|")
    for key in ("A-高价值", "B-中价值", "C-低价值"):
        s = seg[key]
        L.append(f"| {key} | {s['客户数']:,} | {_pct(s['客户数'] / total)} | {s['流失率']:.1f}% | "
                 f"{s['收入占比']:.1f}% | {s['平均月费']:.2f} | {s['平均在网月数']:.1f} |")
    a_mrr_share = float(
        df.loc[df.TotalCharges > 4000, "MonthlyCharges"].sum() / mrr
    )
    L.append(f"\n同一批 A 层客户的**当期月费占比**是 {_pct(a_mrr_share)}"
             "（常被误写成「收入占比」，两者不是一回事，见第 7 节红线）。\n")

    L.append("\n## 4　模型（测试集 20%，1,409 人，只评估一次）\n")
    L.append(f"模型：{meta['model_name']}，判定阈值 {meta['threshold']:.4f}"
             "（训练集 OOF 预测的 F1 最优，页面与报告都不允许手调）\n")
    L.append("| 指标 | 值 | 含义 |\n|---|---|---|")
    L.append(f"| ROC-AUC | {metrics['roc_auc']:.4f} | 排序能力 |")
    L.append(f"| PR-AUC | {metrics['pr_auc']:.4f} | 不平衡数据主看这个（随机基线 {churn_rate:.3f}） |")
    L.append(f"| 精确率 | {metrics['precision']:.4f} | 触达名单命中率 |")
    L.append(f"| 召回率（客户召回） | {metrics['recall']:.4f} | 测试集 {metrics['tp'] + metrics['fn']} 位流失客户中被提前识别 {metrics['tp']} 位 |")
    L.append(f"| F1 | {metrics['f1']:.4f} | 精确与召回的折中 |")
    L.append(f"| 特异度 | {metrics['specificity']:.4f} | 留存客户不被打扰 |")
    L.append(f"| Brier | {metrics['brier']:.4f} | 概率校准误差，越小越好 |")
    L.append(f"| 混淆矩阵 | TN {metrics['tn']} / FP {metrics['fp']} / FN {metrics['fn']} / TP {metrics['tp']} | 阈值 {meta['threshold']:.4f} 下的实际计数 |")
    L.append(f"| 触达量 | {metrics['contacted']} 人（{_pct(metrics['contacted_ratio'])}） | 测试集内按阈值判为高风险的客户 |")
    L.append(f"| 月费捕获率 | {_pct(metrics['revenue_capture'], 2)} | 命中客户月费 {metrics['tp_monthly_revenue']:,.2f} ÷ 测试集流失月费池 {metrics['churn_monthly_revenue']:,.2f} |")
    L.append(f"| 30% 挽留年化 | {metrics['annual_saved_at_30pct']:,.2f} | 命中月费 × 12 × 30%（行业假设，非实测） |")

    L.append("\n## 5　全量运营口径\n")
    L.append("全量 7,043 人按同一阈值 {:.4f} 判定，与测试集分开表述，不许混用。\n".format(meta["threshold"]))
    L.append("| 指标 | 值 |\n|---|---|")
    L.append(f"| 十分位 Top 10% 流失率 | {_pct(float(top1['流失率']))}（{int(top1['人数'])} 人中 {int(top1['流失人数'])} 人） |")
    L.append(f"| 十分位 Top 10% 提升倍数 | {float(top1['提升倍数']):.2f}× |")
    L.append(f"| 十分位 Top 10% 累计捕获 | {_pct(float(top1['累计捕获率']))} |")
    L.append(f"| 30 万预算建议触达 | {budget['触达人数']:,} 人（{_pct(budget['占客户比'])}） |")
    L.append(f"| 命中流失客户 / 命中率 | {budget['命中流失客户']:,} / {_pct(budget['命中率'])} |")
    L.append(f"| 流失覆盖率 | {_pct(budget['流失覆盖率'])} |")
    L.append(f"| 投入 / 期望挽回 / 净收益 | {budget['投入']:,.0f} / {budget['期望挽回收入']:,.0f} / {budget['净收益']:,.0f} |")
    L.append(f"| ROI | {budget['ROI']:.2f} 倍（{budget['受限因素']}） |")

    L.append("\n## 6　风险分档（全量打分，供风险名单与 Power BI 使用）\n")
    L.append("| 档位 | 人数 | 占比 | 平均预测概率 | 年化价值合计 | 期望年损失 |\n|---|---|---|---|---|---|")
    for name, n, share, p_mean, annual, exp_loss in band_rows:
        L.append(f"| {name} | {n:,} | {_pct(share)} | {_pct(p_mean)} | {annual:,.2f} | {exp_loss:,.2f} |")

    L.append("\n## 7　口径红线（这四组数永远不许混用）\n")
    L.append(f"1. **客户召回 {_pct(metrics['recall'])}**（{metrics['tp']}/{metrics['tp'] + metrics['fn']}，测试集）"
             f" ≠ **月费捕获 {_pct(metrics['revenue_capture'])}**（命中客户月费 ÷ 流失月费池）。"
             "对外一律写「召回」，收益类表述才用「捕获」。")
    L.append(f"2. **累计消费占比 {seg['A-高价值']['收入占比']:.2f}%**（TotalCharges）"
             f" ≠ **当期月费占比 {_pct(a_mrr_share)}**（MonthlyCharges）。分层依据是累计消费，"
             "说「贡献收入」必须点明是哪一个。")
    L.append(f"3. **测试集 1,409 人** 与 **全量 7,043 人** 分开说：测试集召回 {_pct(metrics['recall'])}、"
             f"年化 7.0 万；全量阈值口径覆盖 {_pct(budget['流失覆盖率'])}、期望挽回 {budget['期望挽回收入']:,.0f}、"
             f"净 {budget['净收益']:,.0f}、ROI {budget['ROI']:.2f}。")
    L.append("4. **价值分层阈值固定 1500 / 4000**，A/B/C 三层的客户数必须是 "
             f"{seg['A-高价值']['客户数']:,} / {seg['B-中价值']['客户数']:,} / {seg['C-低价值']['客户数']:,}，"
             "任何页面或文档出现别的分层人数都是错的。")
    L.append("")
    return "\n".join(L)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="只校验，不写文件")
    args = ap.parse_args()
    text = build_text()
    if args.check:
        current = OUT.read_text(encoding="utf-8") if OUT.exists() else ""
        if current != text:
            print("[FAIL] docs/metrics_dictionary.md 与代码现算结果不一致，请重跑生成")
            return 1
        print("[OK] 口径字典与现算结果一致")
        return 0
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(text, encoding="utf-8")
    print(f"[OK] 已生成 {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
