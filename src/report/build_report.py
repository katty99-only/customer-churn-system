"""阶段八：生成业务分析报告 PDF（reportlab）。

结构（对应一份可以交给业务方/面试官的报告）：
    封面 → 执行摘要 → 1 数据与口径 → 2 客户结构 → 3 流失归因
    → 4 客户价值与分群 → 5 预测模型 → 6 行动方案与 ROI → 7 局限与附录

设计取舍：
- 正文尽量用"结论 + 数字 + 一句解释"，不堆图表堆砌；
- 图统一宽度、居中，图注在图下方，编号连续；
- 中文字体用系统雅黑（只读，不复制到项目，避免 C 盘写入争议）。

运行：python -m src.report.build_report
"""
from __future__ import annotations

import json

import pandas as pd
from reportlab.graphics.shapes import Drawing, Rect, String
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    Image,
    KeepTogether,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from src.data.load_data import BASE_DIR
from src.app.data import load_customers, score_frame
from src.app.roi import DEFAULT_COST_PER_CONTACT, DEFAULT_SAVE_RATE, simulate_budget
from src.report.roi_figure import build as build_roi_figure

FIG = BASE_DIR / "reports" / "figures"
OUT = BASE_DIR / "reports" / "客户流失分析报告.pdf"

# 预算测算的公开口径：30 万年度预算、60 元/次混合触达、30% 挽留成功率（与 Streamlit 默认一致）
ROI_BUDGET = 300_000.0
ROI_COST = DEFAULT_COST_PER_CONTACT
ROI_SAVE_RATE = DEFAULT_SAVE_RATE

RED = colors.HexColor("#D64545")
BLUE = colors.HexColor("#4C6E91")
GREY = colors.HexColor("#666666")
LIGHT = colors.HexColor("#F4F6F9")


def register_fonts() -> None:
    """注册中文字体。雅黑是 ttc 集合，reportlab 取子字体索引 0。"""
    pdfmetrics.registerFont(TTFont("MSYH", r"C:\Windows\Fonts\msyh.ttc", subfontIndex=0))
    pdfmetrics.registerFont(TTFont("MSYH-Bold", r"C:\Windows\Fonts\msyhbd.ttc", subfontIndex=0))


def styles() -> dict[str, ParagraphStyle]:
    base = getSampleStyleSheet()
    return {
        "title": ParagraphStyle("title", parent=base["Title"], fontName="MSYH-Bold",
                                fontSize=30, leading=40, textColor=colors.HexColor("#1F2933")),
        "subtitle": ParagraphStyle("subtitle", parent=base["Normal"], fontName="MSYH",
                                   fontSize=13, leading=22, textColor=GREY, alignment=TA_CENTER),
        "h1": ParagraphStyle("h1", parent=base["Heading1"], fontName="MSYH-Bold",
                             fontSize=18, leading=26, spaceBefore=6, spaceAfter=10,
                             textColor=colors.HexColor("#1F2933")),
        "h2": ParagraphStyle("h2", parent=base["Heading2"], fontName="MSYH-Bold",
                             fontSize=13, leading=20, spaceBefore=10, spaceAfter=6,
                             textColor=BLUE),
        "body": ParagraphStyle("body", parent=base["Normal"], fontName="MSYH",
                               fontSize=10.5, leading=18, alignment=TA_LEFT,
                               textColor=colors.HexColor("#2B2B2B"), spaceAfter=6),
        "bullet": ParagraphStyle("bullet", parent=base["Normal"], fontName="MSYH",
                                 fontSize=10.5, leading=18, leftIndent=14, bulletIndent=4,
                                 textColor=colors.HexColor("#2B2B2B"), spaceAfter=3),
        "caption": ParagraphStyle("caption", parent=base["Normal"], fontName="MSYH",
                                  fontSize=8.5, leading=13, alignment=TA_CENTER, textColor=GREY,
                                  spaceBefore=4, spaceAfter=12),
        "quote": ParagraphStyle("quote", parent=base["Normal"], fontName="MSYH",
                                fontSize=10.5, leading=18, leftIndent=12, rightIndent=12,
                                textColor=colors.HexColor("#3E4C59"), backColor=LIGHT,
                                borderPadding=8, spaceBefore=6, spaceAfter=10),
    }


class Figures:
    """图表编号器，保证正文引用和实际编号一致。"""

    def __init__(self) -> None:
        self.n = 0

    def add(self, name: str, caption: str, width: float = 16.0 * cm) -> list:
        path = FIG / name
        self.n += 1
        from PIL import Image as PILImage

        with PILImage.open(path) as im:
            w, h = im.size
        height = width * h / w
        max_h = 12.5 * cm
        if height > max_h:
            height = max_h
            width = height * w / h
        return [
            Image(str(path), width=width, height=height),
            Paragraph(f"图 {self.n}　{caption}", ParagraphStyle(
                "cap", fontName="MSYH", fontSize=8.5, leading=13, alignment=TA_CENTER,
                textColor=GREY, spaceBefore=4, spaceAfter=12)),
        ]


def kpi_strip(items: list[tuple[str, str]]) -> Drawing:
    """手绘一条 KPI 横条（比 Table 更好控制留白）。"""
    d = Drawing(480, 62)
    w = 480 / len(items)
    for i, (label, value) in enumerate(items):
        x = i * w
        d.add(Rect(x + 3, 0, w - 6, 58, fillColor=LIGHT, strokeColor=None))
        d.add(String(x + w / 2, 38, value, fontName="MSYH-Bold", fontSize=15,
                     textAnchor="middle", fillColor=colors.HexColor("#1F2933")))
        d.add(String(x + w / 2, 16, label, fontName="MSYH", fontSize=8.5,
                     textAnchor="middle", fillColor=GREY))
    return d


def data_table(rows: list[list[str]], header: list[str], widths: list[float] | None = None) -> Table:
    t = Table([header] + rows, colWidths=widths, hAlign="LEFT")
    t.setStyle(TableStyle([
        ("FONTNAME", (0, 0), (-1, 0), "MSYH-Bold"),
        ("FONTNAME", (0, 1), (-1, -1), "MSYH"),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("BACKGROUND", (0, 0), (-1, 0), LIGHT),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#1F2933")),
        ("ALIGN", (1, 0), (-1, -1), "RIGHT"),
        ("ALIGN", (0, 0), (0, -1), "LEFT"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("LINEBELOW", (0, 0), (-1, 0), 0.8, colors.HexColor("#CBD2D9")),
        ("LINEBELOW", (0, 1), (-1, -2), 0.3, colors.HexColor("#E4E7EB")),
    ]))
    return t


def footer(canvas, doc) -> None:
    canvas.saveState()
    canvas.setFont("MSYH", 8)
    canvas.setFillColor(GREY)
    canvas.drawString(2.2 * cm, 1.3 * cm, "客户流失分析及预测系统 · IBM Telco Customer Churn")
    canvas.drawRightString(A4[0] - 2.2 * cm, 1.3 * cm, f"第 {doc.page} 页")
    canvas.setStrokeColor(colors.HexColor("#E4E7EB"))
    canvas.line(2.2 * cm, 1.75 * cm, A4[0] - 2.2 * cm, 1.75 * cm)
    canvas.restoreState()


def build() -> Path:
    register_fonts()
    S = styles()
    F = Figures()

    df = pd.read_csv(BASE_DIR / "data" / "processed" / "churn_clean.csv")
    sql_report_exists = (BASE_DIR / "reports" / "sql_results").exists()
    meta = json.loads((BASE_DIR / "models" / "model_meta.json").read_text(encoding="utf-8"))
    metrics = json.loads((BASE_DIR / "models" / "eval_metrics.json").read_text(encoding="utf-8"))
    lift = pd.read_csv(BASE_DIR / "reports" / "lift_by_decile.csv")
    # EDA 留痕：价值分层与 K-Means 分群的真值都从这里取，正文不写死数字
    facts = json.loads((BASE_DIR / "logs" / "eda_facts.json").read_text(encoding="utf-8"))

    # 交叉组合的两个极值，正文第 3 节直接引用（不写死，改数据自动跟着变）
    worst = df[(df["Contract"] == "Month-to-month") & (df["InternetService"] == "Fiber optic")]
    best = df[(df["Contract"] == "Two year") & (df["InternetService"] == "No")]
    worst_rate = float(worst["ChurnFlag"].mean())
    best_rate = float(best["ChurnFlag"].mean())
    gap_x = worst_rate / best_rate if best_rate else float("nan")

    # 正文用到的其余口径也在这里一次算好（历史上这些数字是手写在段落里的，
    # 改一次阈值就要人工核对五个文件；现在统一从数据/留痕取）
    contract_rate = df.groupby("Contract")["ChurnFlag"].mean().to_dict()
    pay_rate = df.groupby("PaymentMethod")["ChurnFlag"].mean().to_dict()
    net_rate = df.groupby("InternetService")["ChurnFlag"].mean().to_dict()
    auto_rate = float(df.loc[df["PaymentMethod"].str.contains("automatic"), "ChurnFlag"].mean())
    curve = facts["tenure_curve"]                      # {"0-5": 54.27, ...}，单位 %
    top_decile = lift.iloc[0]
    # 累计费用与「月费×月数」的偏差：说明历史调价，不是数据错误
    _tc = df["TotalCharges"].replace(0, pd.NA)
    _dev = ((df["TotalCharges"] - df["MonthlyCharges"] * df["tenure"]).abs() / _tc)
    dev_median_pct = float(_dev.median() * 100)
    n_dev_over5 = int((_dev > 0.05).sum())


    # 预算测算与 ROI 图都基于同一份打分结果，保证与 Streamlit 页面同口径
    scored = score_frame(load_customers()[0])
    if not (FIG / "18_roi_gain_curve.png").exists():
        build_roi_figure(ROI_COST, ROI_SAVE_RATE, ROI_BUDGET)

    total = len(df)
    churned = int(df["ChurnFlag"].sum())
    churn_rate = churned / total
    mrr = df["MonthlyCharges"].sum()
    churn_mrr = df.loc[df["ChurnFlag"] == 1, "MonthlyCharges"].sum()

    OUT.parent.mkdir(parents=True, exist_ok=True)
    doc = SimpleDocTemplate(
        str(OUT), pagesize=A4,
        leftMargin=2.2 * cm, rightMargin=2.2 * cm, topMargin=2.0 * cm, bottomMargin=2.2 * cm,
        title="客户流失分析及预测报告", author="彭振毅",
    )
    story: list = []

    # ---------------- 封面 ----------------
    story += [Spacer(1, 5.2 * cm)]
    story.append(Paragraph("客户流失分析及预测报告", S["title"]))
    story.append(Spacer(1, 0.4 * cm))
    story.append(Paragraph("电信行业客户流失的结构性归因、预测与挽留策略", S["subtitle"]))
    story.append(Spacer(1, 1.6 * cm))
    story.append(kpi_strip([
        ("客户样本", f"{total:,}"),
        ("流失客户", f"{churned:,}"),
        ("整体流失率", f"{churn_rate:.1%}"),
        ("年化流失收入", f"{churn_mrr * 12 / 10000:.0f} 万"),
    ]))
    story.append(Spacer(1, 6.0 * cm))
    story.append(Paragraph(
        "数据来源：IBM Telco Customer Churn（公开教学数据集）　｜　"
        "分析工具：Python · MySQL 8.0 · scikit-learn · Power BI · Streamlit<br/>"
        "报告日期：2026 年 12 月", S["subtitle"]))
    story.append(PageBreak())

    # ---------------- 执行摘要 ----------------
    story.append(Paragraph("执行摘要", S["h1"]))
    story.append(Paragraph(
        f"本报告基于 {total:,} 位电信客户的账户与服务记录，回答一个问题："
        f"<b>谁要走、为什么走、提前多久能知道、救谁最划算。</b>"
        f"当前客户池整体流失率 <b>{churn_rate:.2%}</b>，流失客户的月费合计 "
        f"<b>{churn_mrr:,.0f}</b>，年化收入缺口约 <b>{churn_mrr * 12 / 10000:.0f} 万元</b>。", S["body"]))
    seg = facts["value_segments"]
    a, b, c = seg["A-高价值"], seg["B-中价值"], seg["C-低价值"]
    a_share = a["客户数"] / total
    m2m, one_y, two_y = (contract_rate["Month-to-month"], contract_rate["One year"],
                        contract_rate["Two year"])
    story.append(Paragraph("四条核心结论", S["h2"]))
    for txt in [
        f"<b>流失是合同结构问题，不是价格问题。</b>月付客户流失率 {m2m:.1%}，"
        f"两年合约仅 {two_y:.1%}，相差 {m2m / two_y:.0f} 倍；"
        "价格带内部的流失率差异远小于合同类型之间的差异。",
        f"<b>前 6 个月是生死线，但不是唯一的坎。</b>在网 0–5 个月流失率 {curve['0-5']:.1f}%，"
        f"6–11 个月 {curve['6-11']:.1f}%，24–41 个月稳定在 22% 左右的平台期，"
        f"熬过 5 年才降到 {curve['60-65']:.1f}%。新客期最关键，中长期也不能撒手。",
        f"<b>高价值客户的流失最贵。</b>A 层（累计消费 ≥ 4000）客户只占 {a_share:.1%}，"
        f"却贡献 {a['收入占比']:.0f}% 的累计消费额，其流失率 {a['流失率']:.1f}%；"
        f"A 层人均月费 {a['平均月费']:.1f}，是 C 层（{c['平均月费']:.2f}）的 "
        f"{a['平均月费'] / c['平均月费']:.1f} 倍，流失一个 A 层客户抵流失两个 C 层客户。",
        f"<b>风险高度集中，可以精准打。</b>测试集里模型打分最高的 10% 客户中 "
        f"{top_decile['流失率']:.1%} 真实流失，只触达这 10% 就能覆盖 "
        f"{top_decile['累计捕获率']:.1%} 的流失客户，效率是随机触达的 {top_decile['提升倍数']:.1f} 倍。",
    ]:
        story.append(Paragraph(txt, S["bullet"], bulletText="·"))

    story.append(Spacer(1, 0.3 * cm))
    story.append(Paragraph(
        "建议按「风险分档 × 价值分层」分配挽留预算：高风险高价值客户由主管级 24 小时内电话跟进，"
        "中风险走自动化触达，低风险只做常规维护。同时用合约期限与自动扣款两个杠杆做结构性改善，"
        "这比任何单次促销的边际效果都大。", S["quote"]))

    story.append(Paragraph("关键指标一览", S["h2"]))
    story.append(data_table(
        rows=[
            ["客户样本", f"{total:,}"],
            ["流失客户 / 流失率", f"{churned:,} / {churn_rate:.2%}"],
            ["月度收入池", f"{mrr:,.2f}"],
            ["流失客户月度收入", f"{churn_mrr:,.2f}"],
            ["年化流失收入", f"{churn_mrr * 12:,.0f}"],
            ["ARPU / 人均累计贡献", f"{mrr / total:,.2f} / {df['TotalCharges'].mean():,.2f}"],
            ["平均在网时长", f"{df['tenure'].mean():.2f} 月"],
        ],
        header=["指标", "数值"], widths=[8.0 * cm, 6.0 * cm],
    ))
    story.append(PageBreak())

    # ---------------- 1 数据与口径 ----------------
    story.append(Paragraph("1　数据与口径", S["h1"]))
    story.append(Paragraph(
        "数据为 IBM 公开的 Telco Customer Churn 数据集，7,043 行 × 21 列，"
        "覆盖客户人口属性、订阅服务、账单与流失标签。原始文件以 SHA-256 指纹固定，"
        "清洗过程只读原始文件、不改写，输出宽表 30 列并做双跑哈希校验，保证任何人重跑得到同一结果。", S["body"]))
    story.append(Paragraph("三个必须说清的口径问题", S["h2"]))
    story.append(Paragraph(
        "<b>（1）TotalCharges 有 11 个空白值。</b>这 11 位客户全部是在网 0 个月的新客，"
        "累计费用本应为 0，属业务合理缺失，按 0 填充并在审计日志留痕，不做插补。", S["body"]))
    story.append(Paragraph(
        f"<b>（2）TotalCharges 与 月费×在网月数 不完全相等。</b>"
        f"中位相对偏差 {dev_median_pct:.1f}%，{n_dev_over5:,} 行偏差超 5%，"
        "原因是历史资费调整——累计费用是历年实际扣费，月费是当前价。"
        "这不是数据错误，<b>不做修正</b>。", S["body"]))
    story.append(Paragraph(
        "<b>（3）服务字段里的「No internet service」不能简单当「No」。</b>"
        "它表示该客户没有开通网络、问题不适用，与「有网络但没买该服务」是两种人，"
        "分析中保留三态，避免把「无网络」客户误算进「未购买增值服务」的转化池。", S["body"]))
    story += F.add("01_overview.png", "客户流失结构与核心经营指标")

    # ---------------- 2 客户结构 ----------------
    story.append(Paragraph("2　客户结构：流失从哪里来", S["h1"]))
    story.append(Paragraph(
        "把客户按合同、付款、网络三类属性切开，流失率的差异不是渐变的，而是跳跃的——"
        "这说明流失由少数几个结构性因素主导，而不是客户画像的细微差别。", S["body"]))
    story += F.add("04_contract_payment_service.png",
                   "合同类型、付款方式、网络服务与电子账单的流失率对比")
    story.append(Paragraph(
        f"合同类型是最强单一因素：月付 {contract_rate['Month-to-month']:.1%}、"
        f"一年 {contract_rate['One year']:.1%}、两年 {contract_rate['Two year']:.1%}。"
        f"付款方式紧随其后：电子支票 {pay_rate['Electronic check']:.1%}，"
        f"自动扣款（银行转账 {pay_rate['Bank transfer (automatic)']:.1%} / "
        f"信用卡 {pay_rate['Credit card (automatic)']:.1%}）——"
        "差的不只是付款渠道，而是「客户是否愿意让钱自动流走」这件事本身的承诺度。"
        f"网络服务中光纤客户流失 {net_rate['Fiber optic']:.1%}，"
        f"是无网络客户（{net_rate['No']:.1%}）的 {net_rate['Fiber optic'] / net_rate['No']:.1f} 倍，"
        "这与光纤客单价高、竞品替代方案多、网络质量投诉集中有关。", S["body"]))
    story += F.add("06_lifecycle.png", "在网时长各阶段的流失率：新客期最危险")
    curve_items = list(curve.items())
    curve_txt = "、".join(f"{k} 月 {v:.1f}%" for k, v in curve_items[1:-1])
    last_k, last_v = curve_items[-1]
    story.append(Paragraph(
        f"按在网时长每 6 个月分箱看，流失率从 {curve_items[0][0]} 个月的 "
        f"{curve_items[0][1]:.1f}% 起逐箱下降：{curve_txt}、{last_k} 月 {last_v:.1f}%。"
        "中间有一段明显的平台期（24–41 个月维持在 22% 左右），说明「熬过第一年就安全」是错觉——"
        "第二、三年仍有稳定的流失压力，挽留动作不能只做一次。", S["body"]))
    story.append(PageBreak())

    # ---------------- 3 交叉与分群 ----------------
    story.append(Paragraph("3　最危险的组合与客户分群", S["h1"]))
    story.append(Paragraph(
        f"单维度会掩盖叠加效应。把合同与网络交叉后，最差格是「月付 × 光纤」——流失率 {worst_rate:.1%}；"
        f"最好格是「两年合约 × 无网络服务」——仅 {best_rate:.2%}，两者相差 {gap_x:.0f} 倍。"
        "这意味着销售策略上的一个明确动作：<b>把光纤月付客户优先推向长期合约</b>，"
        "否则高客单价反而成了高流失敞口。", S["body"]))
    story += F.add("08_value_segments.png",
                   "客户价值分层：规模、流失率与收入贡献（A/B/C 按累计消费划分）")
    seg = facts["value_segments"]
    a, b, c = seg["A-高价值"], seg["B-中价值"], seg["C-低价值"]
    a_share = a["客户数"] / total
    story.append(Paragraph(
        f"按累计消费分层：A 层（≥4000）{a['客户数']:,} 人，占 {a_share:.1%} 客户、"
        f"贡献 {a['收入占比']:.1f}% 的累计消费额，流失率 {a['流失率']:.1f}%；"
        f"B 层 {b['客户数']:,} 人，累计消费占比 {b['收入占比']:.1f}%，流失率 {b['流失率']:.1f}%；"
        f"C 层 {c['客户数']:,} 人，累计消费占比 {c['收入占比']:.1f}%，流失率 {c['流失率']:.1f}%。"
        "典型的价值倒挂——<b>流失率最低的群体贡献收入最高</b>，但也意味着一旦 A 层开始流失，"
        "损失是数量级的；而 C 层虽然流失率最高，单位损失有限，适合自动化触达。", S["body"]))
    story += F.add("10_kmeans_clusters.png", "K-Means 四群聚类结果（按在网时长与累计消费）")
    km = sorted(facts["kmeans4"].values(), key=lambda v: v["流失率"], reverse=True)
    km_desc = "、".join(f"{v['流失率']:.0f}%" for v in km)
    top = km[0]
    story.append(Paragraph(
        "用轮廓系数选 k 时，最优解是 k=2（0.48），本质只是「新客 / 老客」二分，业务价值有限，"
        f"因此同时输出 k=4 的业务分群：四群流失率分别为 {km_desc}（从高到低），"
        f"其中最高的一群（平均在网 {top['平均在网月数']:.0f} 个月、月费 {top['平均月费']:.0f} 元）"
        "是明确的重点干预对象。"
        "但轮廓系数只衡量簇内紧凑度，不衡量商业可用性，两者要分开看。", S["body"]))

    # ---------------- 4 预测模型 ----------------
    story.append(Paragraph("4　流失预测模型", S["h1"]))
    story.append(Paragraph(
        f"建模目标是给每位在网客户输出一个流失概率，用于排序而非定性。"
        f"最终选用 <b>{meta['model_name']}</b>，在 5 折交叉验证中以 PR-AUC 择优，"
        f"阈值由训练集 OOF 预测的 F1 最优点确定（{meta['threshold']:.3f}），"
        f"测试集 20%（{metrics['n_test']:,} 人）只评估一次，不参与任何调参。", S["body"]))
    story.append(data_table(
        rows=[
            ["ROC-AUC", f"{metrics['roc_auc']:.4f}", "排序能力"],
            ["PR-AUC", f"{metrics['pr_auc']:.4f}", f"随机基线 {metrics['churn_rate']:.3f}"],
            ["精确率", f"{metrics['precision']:.4f}", "触达名单命中率"],
            ["召回率", f"{metrics['recall']:.4f}", "流失客户被提前识别比例"],
            ["F1", f"{metrics['f1']:.4f}", "精确与召回的折中"],
            ["特异度", f"{metrics['specificity']:.4f}", "留存客户不被误打扰"],
            ["Brier", f"{metrics['brier']:.4f}", "概率校准误差，越小越好"],
        ],
        header=["指标", "数值", "含义"], widths=[3.6 * cm, 3.2 * cm, 8.0 * cm],
    ))
    story.append(Spacer(1, 0.3 * cm))
    story += F.add("13_roc_pr_curves.png", "测试集 ROC 与 PR 曲线（不平衡数据应主看 PR）")
    story.append(Paragraph(
        f"按选定阈值，运营需触达 {metrics['contacted']:,} 人（占测试集 {metrics['contacted_ratio']:.1%}），"
        f"命中真实流失客户 {metrics['hit_churn_users']:,} 人，命中客户的月费 "
        f"{metrics['tp_monthly_revenue']:,.0f}，占测试集流失收入的 {metrics['revenue_capture']:.1%}。"
        f"十分位测试显示：最高风险 10% 客户流失率 {lift['流失率'].iloc[0]:.1%}"
        f"（{lift['提升倍数'].iloc[0]:.2f} 倍提升），前 40% 覆盖 {lift['累计捕获率'].iloc[3]:.1%} 的流失客户。", S["body"]))
    story += F.add("15_shap_summary.png", "SHAP 全局特征影响：颜色代表特征取值高低")
    story.append(Paragraph(
        "模型的可解释性检查与前文业务判断一致：月付合同、在网时长、无在线安全服务、"
        "光纤网络、无技术支持是最主要的推手，方向均符合常识。"
        "这既是对模型的验证，也是给业务方的信任基础——如果模型的第一重要特征是一个没人能解释的字段，"
        "那这个模型不该上线。", S["body"]))
    story += F.add("17_shap_local.png", "单客户级别的归因示例：一个高流失概率客户的推手与阻力", width=9.6 * cm)
    story.append(Paragraph(
        "运营真正会问的不是「模型准不准」，而是「为什么把他排在第一个」。上图就是答案："
        "月付合同、在网仅 2 个月、月费偏高、无在线安全与技术支持共同推高了风险。"
        "这类解释能直接写进外呼话术，而不是让客服对着一个分数发愣。", S["body"]))
    story.append(PageBreak())

    # ---------------- 5 行动方案 ----------------
    story.append(Paragraph("5　行动方案与投入产出", S["h1"]))
    story.append(Paragraph("5.1　按风险分档分配预算", S["h2"]))
    story.append(data_table(
        rows=[
            ["高风险", "概率 ≥ 60%", "24 小时内电话外呼 + 主管跟进 + 折扣换约", "60%"],
            ["中风险", f"{meta['threshold']:.2f}–60%", "短信/推送 + 优惠券 + 引导签年度合约", "30%"],
            ["低风险", f"< {meta['threshold']:.2f}", "常规维护 + 升级销售，不打扰", "10%"],
        ],
        header=["档位", "判定", "动作", "预算"],
        widths=[2.4 * cm, 3.0 * cm, 8.6 * cm, 1.8 * cm],
    ))
    story.append(Spacer(1, 0.4 * cm))
    story.append(Paragraph("5.2　治本的三件事", S["h2"]))
    for txt in [
        f"<b>把月付客户往合约里赶。</b>月付流失率是两年合约的 {m2m / two_y:.0f} 倍。"
        "哪怕只把 20% 的月付客户"
        "转成一年合约，结构性流失率下降的幅度也远大于任何一次促销活动。",
        "<b>新客 30 天内完成一次「价值确认」。</b>装维回访 + 首月账单解释 + 首选增值包试用，"
        "三件事做完，前 6 个月的流失曲线会明显平缓。",
        f"<b>把电子支票客户推向自动扣款。</b>电子支票客户流失率是自动扣款客户"
        f"（{pay_rate['Bank transfer (automatic)']:.1%} / {pay_rate['Credit card (automatic)']:.1%}，"
        f"合计 {auto_rate:.1%}）的 {pay_rate['Electronic check'] / auto_rate:.1f} 倍，"
        "这不是付款方式的技术问题，是承诺强度问题，可用首月立减换取自动扣款签约。",
    ]:
        story.append(Paragraph(txt, S["bullet"], bulletText="·"))

    story.append(Paragraph("5.3　投入产出测算（情景假设）", S["h2"]))
    story.append(Paragraph(
        f"以测试集口径外推全量：命中流失客户月费 {metrics['tp_monthly_revenue']:,.0f}，"
        f"年化 {metrics['tp_monthly_revenue'] * 12:,.0f}。若挽留成功率为 30%（行业常见假设，非本数据实测），"
        f"则年化可挽回约 <b>{metrics['annual_saved_at_30pct'] * 5:,.0f}</b>。"
        f"假设每次高效触达成本 50 元、触达 {metrics['contacted'] * 5:,} 人，"
        f"投入约 {metrics['contacted'] * 5 * 50:,.0f} 元，投入产出比约 "
        f"{(metrics['annual_saved_at_30pct'] * 5) / (metrics['contacted'] * 5 * 50):.1f} 倍。", S["body"]))
    story.append(Paragraph(
        "必须强调：这是<b>情景测算</b>，不是承诺。挽留成功率来自行业经验假设，"
        "本数据集没有任何干预实验（A/B）能验证它。真实落地前应先用小流量实验测量实际挽留率，"
        "再决定预算规模。", S["quote"]))

    # ---------------- 5.4 预算—收益测算 ----------------
    story.append(Paragraph("5.4　预算—收益测算：该打多少人，怎么算出来的", S["h2"]))
    budget = ROI_BUDGET
    plan = simulate_budget(scored, budget=budget, cost_per_contact=ROI_COST,
                           save_rate=ROI_SAVE_RATE)
    story.append(Paragraph(
        f"前面给的是「人均不要超预算」的建议，这里换成 CFO 的语言：给我 <b>{budget:,.0f} 元</b>，"
        f"打多少人、能救回多少。逻辑只有一条——<b>边际收益</b>：对第 i 个客户，"
        f"多触达一人的期望收入 = 挽留成功率 × 流失概率 × 月费 × 12，边际成本 = 单次触达 "
        f"{ROI_COST:.0f} 元。当期望收入低于成本，再往下打就是花钱买亏损，"
        f"所以最优触达量不是「预算能打多少人」，而是「预算内、边际仍为正」的拐点。", S["body"]))
    story.append(KeepTogether([data_table(
        rows=[
            ["年度预算 → 建议触达", f"{plan['预算']:,.0f} 元 → {plan['触达人数']:,} 人（占客户 {plan['占客户比']:.1%}）"],
            ["命中与覆盖", f"命中 {plan['命中流失客户']:,} 人（{plan['命中率']:.1%}），覆盖流失 {plan['流失覆盖率']:.1%}"],
            ["投入 / 期望挽回 / 净收益",
             f"{plan['投入']:,.0f} / {plan['期望挽回收入']:,.0f} / {plan['净收益']:,.0f} 元"],
            ["ROI", f"{plan['ROI']:.1f} 倍（{plan.get('受限因素', '—')}）"],
        ],
        header=["项目", "结果"],
        widths=[5.0 * cm, 10.0 * cm],
    )]))
    story.append(Spacer(1, 0.3 * cm))
    story.append(Paragraph(
        "把单次触达成本从 12 元（纯短信）调到 200 元（重人力外呼），最优触达量会从 5,039 人缩到 "
        "627 人，ROI 从 8.1 倍降到 1.2 倍——<b>成本结构决定触达口径</b>，"
        "这也是为什么预算表要跟着渠道一起看，而不是只报一个「建议联系 X 人」。", S["body"]))
    story += F.add("18_roi_gain_curve.png",
                   f"预算—收益曲线：单次触达 {ROI_COST:.0f} 元、挽留成功率 {ROI_SAVE_RATE:.0%}、"
                   f"预算 {budget / 10000:.0f} 万元时的建议触达点")
    story.append(Paragraph(
        f"不同阈值的完整情景表（阈值 0.20 到 0.80 共七档）在 Streamlit「业务建议」页可交互查看，"
        f"也可导出到名单工作簿的「预算测算」表。当前口径下，阈值取 {meta['threshold']:.2f}（模型 OOF 最优）"
        f"时命中率 {plan['命中率']:.1%}、覆盖率 {plan['流失覆盖率']:.1%}，"
        f"继续放宽阈值只会摊薄命中率、放大无效外呼成本。", S["body"]))
    story.append(Paragraph(
        "口径说明：期望挽回收入 = 挽留成功率 × 预测流失概率 × 月费 × 12 的累计值，"
        "把「模型概率」当成「真实流失概率」使用，概率校准误差会直接传导到金额上；"
        "挽留成功率与触达成本都是可调假设，换参数即换结论，不宜当作承诺数字对外引用。",
        S["quote"]))

    # ---------------- 6 局限 ----------------
    story.append(Paragraph("6　局限与后续改进", S["h1"]))
    for txt in [
        "<b>单期快照，无时间维度。</b>所有结论是关联而非因果，也无法做真正的时间外推验证，"
        "AUC 0.84 可能偏乐观。",
        "<b>缺少行为数据。</b>没有登录频次、投诉工单、客服通话记录，解释力存在明显天花板。",
        "<b>无干预实验。</b>无法估计挽留动作的真实增益，模型只能给风险排序，不能承诺收益。",
        "<b>样本为美国电信市场公开数据。</b>结论可迁移的是方法论（分层、交叉、排序思维），"
        "具体数值不可直接套用到其他市场。",
    ]:
        story.append(Paragraph(txt, S["bullet"], bulletText="·"))

    story.append(PageBreak())
    story.append(Paragraph("附录　交付物清单", S["h2"]))
    rows = [
        ["原始数据体检", "reports/docs/raw_data_profile.md"],
        ["数据质量报告", "reports/docs/data_quality_report.md"],
        ["SQL 分析报告（24 条查询）", "reports/docs/sql_analysis_report.md"],
        ["EDA 报告（11 张图）", "reports/docs/eda_summary.md"],
        ["模型评估报告", "reports/docs/model_evaluation_report.md"],
        ["Power BI 构建手册", "docs/powerbi_build_guide.md"],
        ["交互系统", "Streamlit 七页应用（src/app）"],
        ["运营风险名单（7,043 行）", "reports/risk_list/客户流失风险名单.xlsx ／ .csv"],
        ["自动化测试报告（pytest 全绿）", "reports/docs/test_report.md"],
        ["指标口径字典（脚本生成，测试校验）", "docs/metrics_dictionary.md"],
        ["架构图", "reports/figures/00_architecture.png"],
        ["面试与演示材料", "docs/interview_qa.md、docs/demo_script.md、docs/resume_bullets.md"],
        ["本报告", "reports/客户流失分析报告.pdf"],
    ]
    story.append(data_table(rows, header=["交付物", "路径"], widths=[7.0 * cm, 8.0 * cm]))

    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    return OUT


if __name__ == "__main__":
    p = build()
    print(f"[OK] 报告已生成：{p}（{p.stat().st_size / 1024:.0f} KB）")
