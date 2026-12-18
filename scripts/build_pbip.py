"""生成 Power BI 项目（PBIP）文本定义：4 页仪表板 + 语义模型度量。

背景：pbix 是带内容签名的二进制包，离线改任何内容都会被 Power BI 判为损坏
（见 PROJECT_PROGRESS 10.20 节四个探针实验）。PBIP 是纯文本项目目录，
Power BI Desktop 可直接打开，因此仪表板的页面/视觉对象全部由本脚本生成。

用法：
    python -m scripts.build_pbip            # 生成报表页 + 语义模型度量
    python -m scripts.build_pbip --report   # 只生成报表页
    python -m scripts.build_pbip --model    # 只生成语义模型度量
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PBIP_DIR = ROOT / "powerbi" / "pbip"
REPORT_DIR = PBIP_DIR / "churn_dashboard.Report"
MODEL_DIR = PBIP_DIR / "churn_dashboard.SemanticModel"
TABLE_TMDL = MODEL_DIR / "definition" / "tables" / "churn_clean.tmdl"

ENTITY = "churn_clean"
PAGE_W, PAGE_H = 1920, 1080
VISUAL_SCHEMA = (
    "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/"
    "visualContainer/2.16.0/schema.json"
)
PAGE_SCHEMA = (
    "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/"
    "page/2.2.0/schema.json"
)
PAGES_SCHEMA = (
    "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/"
    "pagesMetadata/1.1.0/schema.json"
)


def oid(*parts: str) -> str:
    """稳定 16 位十六进制 id，保证重复生成不产生 diff 噪音。"""
    return hashlib.sha1("|".join(parts).encode("utf-8")).hexdigest()[:16]


# --------------------------------------------------------------------------
# 语义模型：度量 + 计算列（TMDL 片段，插到 table 头部）
# --------------------------------------------------------------------------
MEASURES = [
    ("客户总数", "COUNTROWS('churn_clean')", "#,##0"),
    ("流失客户数", "CALCULATE(COUNTROWS('churn_clean'), 'churn_clean'[ChurnFlag] = 1)", "#,##0"),
    ("流失率", "DIVIDE([流失客户数], [客户总数])", "0.0%"),
    ("月度收入", "SUM('churn_clean'[MonthlyCharges])", "#,##0"),
    ("流失月费", "CALCULATE(SUM('churn_clean'[MonthlyCharges]), 'churn_clean'[ChurnFlag] = 1)", "#,##0"),
    ("ARPU", "DIVIDE([月度收入], [客户总数])", "0.00"),
    ("平均在网月数", "AVERAGE('churn_clean'[tenure])", "0.0"),
    ("累计消费额", "SUM('churn_clean'[TotalCharges])", "#,##0"),
    ("A层客户数", "CALCULATE([客户总数], 'churn_clean'[价值分层] = \"A 高价值\")", "#,##0"),
    ("B层客户数", "CALCULATE([客户总数], 'churn_clean'[价值分层] = \"B 中价值\")", "#,##0"),
    ("C层客户数", "CALCULATE([客户总数], 'churn_clean'[价值分层] = \"C 长尾\")", "#,##0"),
    ("A层流失率", "CALCULATE([流失率], 'churn_clean'[价值分层] = \"A 高价值\")", "0.0%"),
    ("B层流失率", "CALCULATE([流失率], 'churn_clean'[价值分层] = \"B 中价值\")", "0.0%"),
    ("C层流失率", "CALCULATE([流失率], 'churn_clean'[价值分层] = \"C 长尾\")", "0.0%"),
    ("A层累计消费占比",
     "DIVIDE(CALCULATE([累计消费额], 'churn_clean'[价值分层] = \"A 高价值\"), [累计消费额])", "0.0%"),
    ("A层月费占比",
     "DIVIDE(CALCULATE([月度收入], 'churn_clean'[价值分层] = \"A 高价值\"), [月度收入])", "0.0%"),
    ("流失月费占比", "DIVIDE([流失月费], [月度收入])", "0.0%"),
    # 卡片用文本度量：表格/卡片视觉对象会对 ≥1000 的数值自动缩写成「7 千」，
    # 用 FORMAT 返回文本可以强制显示精确千分位，和 PDF 报告口径一致。
    ("客户总数文本", "FORMAT([客户总数], \"#,##0\")", ""),
    ("流失客户数文本", "FORMAT([流失客户数], \"#,##0\")", ""),
    ("月度收入文本", "FORMAT([月度收入], \"#,##0\")", ""),
    ("流失月费文本", "FORMAT([流失月费], \"#,##0\")", ""),
    ("A层客户数文本", "FORMAT([A层客户数], \"#,##0\")", ""),
    ("B层客户数文本", "FORMAT([B层客户数], \"#,##0\")", ""),
    ("C层客户数文本", "FORMAT([C层客户数], \"#,##0\")", ""),
]

CALC_COLUMN = (
    "column 价值分层",
    "SWITCH(TRUE(), 'churn_clean'[TotalCharges] >= 4000, \"A 高价值\", "
    "'churn_clean'[TotalCharges] >= 1500, \"B 中价值\", \"C 长尾\")",
)

BASE_TMDL = ROOT / "powerbi" / "pbip_base" / "churn_clean.base.tmdl"
DAX_FILE = ROOT / "powerbi" / "measures.dax"


def dax_text() -> str:
    """把 MEASURES / CALC_COLUMN 渲染成可直接粘贴的 DAX 库（与 TMDL 同源）。

    历史教训：measures.dax 曾手写成「流失客户月度收入 / A-高价值」另一套命名，
    与实际进模型的名字（流失月费 / A 高价值）对不上，谁照抄谁报错。
    """
    lines = [
        "// =============================================================",
        "// measures.dax —— Power BI 度量值库（由 scripts/build_pbip.py 生成，勿手改）",
        "// 模型：单表 churn_clean（7,043 行）；比率一律用 DIVIDE，避免除零。",
        "// 与 powerbi/pbip/churn_dashboard.SemanticModel 里的 TMDL 逐条同源。",
        "// =============================================================",
        "",
        f"// ---------- 计算列：{CALC_COLUMN[0].replace('column ', '')} ----------",
        f"{CALC_COLUMN[0].replace('column ', '')} =",
        f"    {CALC_COLUMN[1]}",
        "",
    ]
    for name, expr, fmt in MEASURES:
        lines.append(f"// 显示格式：{fmt}" if fmt else "// 显示格式：无（文本度量，卡片专用，防自动缩写）")
        lines.append(f"{name} =")
        lines.append(f"    {expr}")
        lines.append("")
    return "\n".join(lines)


def write_dax_library() -> None:
    DAX_FILE.write_text(dax_text(), encoding="utf-8")
    print(f"[dax] {len(MEASURES)} 条度量 + 1 个计算列 → {DAX_FILE.relative_to(ROOT)}")


def build_model() -> None:
    """以 Power BI 原始生成的 TMDL 为基线，注入计算列与度量（幂等）。"""
    rows = BASE_TMDL.read_text(encoding="utf-8").splitlines()
    assert rows[0].startswith("table "), rows[0]

    lines: list[str] = [rows[0], ""]
    name, expr = CALC_COLUMN
    lines.append(f"\t{name} = {expr}")
    lines.append("\t\tdataType: string")
    lines.append(f"\t\tlineageTag: {oid('col', name)}")
    lines.append("")
    for m_name, m_expr, fmt in MEASURES:
        lines.append(f"\tmeasure {m_name} = {m_expr}")
        if fmt:
            lines.append(f"\t\tformatString: {fmt}")
        lines.append(f"\t\tlineageTag: {oid('measure', m_name)}")
        lines.append("")

    body = rows[1:]
    # 表级属性（lineageTag 等）必须紧跟 table 声明，度量/列按顺序排在后面
    idx = next(
        i for i, ln in enumerate(body) if ln.startswith("\tmeasure ") or ln.startswith("\tcolumn ")
    )
    new_text = "\n".join([rows[0]] + body[:idx] + lines[1:] + body[idx:]) + "\n"
    TABLE_TMDL.write_text(new_text, encoding="utf-8")
    print(f"[model] measures={len(MEASURES)} + 计算列 1 → {TABLE_TMDL.relative_to(ROOT)}")


# --------------------------------------------------------------------------
# 报表页构造
# --------------------------------------------------------------------------
def _lit(value: str) -> dict:
    return {"expr": {"Literal": {"Value": value}}}


def _prop(value: str) -> list[dict]:
    return [{"properties": {"show": _lit(value)}}]


def _title(text: str) -> list[dict]:
    return [
        {
            "properties": {
                "show": _lit("true"),
                "text": _lit(f"'{text}'"),
                "fontSize": _lit("14D"),
                "bold": _lit("true"),
                "alignment": _lit("'left'"),
            }
        }
    ]


def field_column(col: str) -> dict:
    return {"Column": {"Expression": {"SourceRef": {"Entity": ENTITY}}, "Property": col}}


def field_measure(name: str) -> dict:
    return {"Measure": {"Expression": {"SourceRef": {"Entity": ENTITY}}, "Property": name}}


def _projection(field: dict, query_ref: str, native: str, active: bool = False) -> dict:
    proj = {"field": field, "queryRef": query_ref, "nativeQueryRef": native}
    if active:
        proj["active"] = True
    return proj


def card(name: str, x: int, y: int, w: int, h: int, measure: str, title: str, z: int = 0) -> dict:
    """经典卡片视觉对象：只显示标题 + 数值，不显示字段名小标签。"""
    proj = _projection(field_measure(measure), f"{ENTITY}.{measure}", measure)
    return {
        "$schema": VISUAL_SCHEMA,
        "name": name,
        "position": {"x": x, "y": y, "z": z, "height": h, "width": w, "tabOrder": z},
        "visual": {
            "visualType": "card",
            "query": {"queryState": {"Values": {"projections": [proj]}}},
            "objects": {
                "title": _title(title),
                "labels": [{"properties": {"fontSize": _lit("26D"), "bold": _lit("true")}}],
                "categoryLabels": [{"properties": {"show": _lit("false")}}],
            },
            "visualContainerObjects": {
                "title": _title(title),
                "background": [
                    {
                        "properties": {
                            "show": _lit("true"),
                            "color": _lit("'#FFFFFF'"),
                            "transparency": _lit("0D"),
                        }
                    }
                ],
                "border": [{"properties": {"show": _lit("true"), "radius": _lit("8D")}}],
            },
            "drillFilterOtherVisuals": True,
        },
    }


def bar(
    name: str,
    x: int,
    y: int,
    w: int,
    h: int,
    category: str,
    measure: str,
    title: str,
    series: str | None = None,
    z: int = 0,
    stacked: bool = False,
) -> dict:
    qs = {
        "Category": {
            "projections": [
                _projection(
                    field_column(category), f"{ENTITY}.{category}", category, active=True
                )
            ]
        },
        "Y": {"projections": [_projection(field_measure(measure), f"{ENTITY}.{measure}", measure)]},
    }
    if series:
        qs["Series"] = {
            "projections": [_projection(field_column(series), f"{ENTITY}.{series}", series)]
        }
    objects: dict = {
        "title": _title(title),
        "legend": _prop("true" if series else "false"),
        "labels": _prop("true"),
        "categoryAxis": _prop("true"),
        "valueAxis": _prop("true"),
    }
    if series:
        objects["legend"] = [{"properties": {"show": _lit("true"), "position": _lit("'Top'")}}]
    return {
        "$schema": VISUAL_SCHEMA,
        "name": name,
        "position": {"x": x, "y": y, "z": z, "height": h, "width": w, "tabOrder": z},
        "visual": {
            "visualType": "barChart" if stacked is False else "barChart",
            "query": {"queryState": qs},
            "objects": objects,
            "visualContainerObjects": {
                "title": _title(title),
                "background": [
                    {
                        "properties": {
                            "show": _lit("true"),
                            "color": _lit("'#FFFFFF'"),
                            "transparency": _lit("0D"),
                        }
                    }
                ],
                "border": [{"properties": {"show": _lit("true"), "radius": _lit("8D")}}],
            },
            "drillFilterOtherVisuals": True,
        },
    }


def table_visual(
    name: str, x: int, y: int, w: int, h: int, columns: list[str], title: str, z: int = 0
) -> dict:
    projs = [
        _projection(field_column(c), f"{ENTITY}.{c}", c, active=(i == 0))
        for i, c in enumerate(columns)
    ]
    return {
        "$schema": VISUAL_SCHEMA,
        "name": name,
        "position": {"x": x, "y": y, "z": z, "height": h, "width": w, "tabOrder": z},
        "visual": {
            "visualType": "tableEx",
            "query": {"queryState": {"Values": {"projections": projs}}},
            "objects": {"title": _title(title)},
            "drillFilterOtherVisuals": True,
        },
    }


def textbox(name: str, x: int, y: int, w: int, h: int, paragraphs: list[tuple[str, str, bool]], z: int = 0) -> dict:
    runs = []
    for text, size, bold in paragraphs:
        runs.append(
            {
                "textRuns": [
                    {
                        "value": text,
                        "textStyle": {
                            "fontSize": f"{size}pt",
                            "fontWeight": "bold" if bold else "normal",
                        },
                    }
                ]
            }
        )
    return {
        "$schema": VISUAL_SCHEMA,
        "name": name,
        "position": {"x": x, "y": y, "z": z, "height": h, "width": w, "tabOrder": z},
        "visual": {
            "visualType": "textbox",
            "objects": {"general": [{"properties": {"paragraphs": runs}}]},
            "drillFilterOtherVisuals": True,
        },
    }


def page(page_key: str, display_name: str, visuals: list[dict]) -> tuple[str, dict, dict[str, dict]]:
    pid = oid("page", page_key)
    page_json = {
        "$schema": PAGE_SCHEMA,
        "name": pid,
        "displayName": display_name,
        "displayOption": "FitToPage",
        "height": PAGE_H,
        "width": PAGE_W,
    }
    vis = {v["name"]: v for v in visuals}
    return pid, page_json, vis


def kpi_row(specs: list[tuple[str, str]], y: int = 104, page_key: str = "") -> list[dict]:
    out = []
    w, gap, x0 = 292, 18, 40
    for i, (measure, title) in enumerate(specs):
        out.append(
            card(
                oid("card", page_key, measure),
                x0 + i * (w + gap),
                y,
                w,
                128,
                measure,
                title,
                z=i,
            )
        )
    return out


def build_report() -> None:
    pages: list[tuple[str, dict, dict[str, dict]]] = []

    # ---------------- 第 1 页：总览 ----------------
    p1 = "overview"
    v1: list[dict] = [
        textbox(
            oid("tb", p1, "title"),
            40,
            24,
            1400,
            74,
            [("客户流失分析总览", 24, True), ("7,043 位客户 · 流失率 26.5% · 月度月费池 456,117", 12, False)],
            z=0,
        )
    ]
    v1 += kpi_row(
        [
            ("客户总数文本", "客户总数"),
            ("流失客户数文本", "流失客户"),
            ("流失率", "流失率"),
            ("月度收入文本", "月度收入（元/月）"),
            ("流失月费文本", "流失月费（元/月）"),
            ("ARPU", "ARPU（元/月）"),
        ],
        page_key=p1,
    )
    v1 += [
        bar(
            oid("bar", p1, "contract"),
            40,
            260,
            592,
            400,
            "Contract",
            "流失率",
            "按合同类型的流失率",
            z=10,
        ),
        bar(
            oid("bar", p1, "payment"),
            664,
            260,
            592,
            400,
            "PaymentMethod",
            "流失率",
            "按付款方式的流失率",
            z=11,
        ),
        bar(
            oid("bar", p1, "internet"),
            1288,
            260,
            592,
            400,
            "InternetService",
            "流失率",
            "按网络服务的流失率",
            z=12,
        ),
        bar(
            oid("bar", p1, "tenure"),
            40,
            690,
            900,
            350,
            "TenureBucket",
            "流失率",
            "按在网时长的流失率（月）",
            z=13,
        ),
        bar(
            oid("bar", p1, "monthly"),
            964,
            690,
            916,
            350,
            "MonthlyBucket",
            "流失率",
            "按月费区间的流失率",
            z=14,
        ),
    ]
    pages.append(page(p1, "01 客户流失总览", v1))

    # ---------------- 第 2 页：结构拆解 ----------------
    p2 = "structure"
    v2: list[dict] = [
        textbox(
            oid("tb", p2, "title"),
            40,
            24,
            1400,
            74,
            [
                ("结构与交叉拆解", 24, True),
                ("合同 × 付款方式 × 网络服务：找流失率最高的组合", 12, False),
            ],
            z=0,
        ),
        bar(
            oid("bar", p2, "contract_pay"),
            40,
            120,
            912,
            440,
            "PaymentMethod",
            "流失率",
            "付款方式 × 合同类型（流失率）",
            series="Contract",
            z=10,
        ),
        bar(
            oid("bar", p2, "internet_contract"),
            972,
            120,
            908,
            440,
            "InternetService",
            "流失率",
            "网络服务 × 合同类型（流失率）",
            series="Contract",
            z=11,
        ),
        bar(
            oid("bar", p2, "services"),
            40,
            584,
            912,
            456,
            "ServiceCount",
            "流失率",
            "按订阅服务数量（流失率）",
            z=12,
        ),
        bar(
            oid("bar", p2, "techsupport"),
            972,
            584,
            908,
            456,
            "TechSupport",
            "流失率",
            "按技术支持开通情况（流失率）",
            z=13,
        ),
    ]
    pages.append(page(p2, "02 结构与交叉", v2))

    # ---------------- 第 3 页：价值分层 ----------------
    p3 = "segment"
    v3: list[dict] = [
        textbox(
            oid("tb", p3, "title"),
            40,
            24,
            1400,
            74,
            [
                ("客户价值分层", 24, True),
                ("按累计消费额分层：A ≥ 4,000 / B 1,500–4,000 / C < 1,500", 12, False),
            ],
            z=0,
        )
    ]
    v3 += kpi_row(
        [
            ("A层客户数文本", "A 层客户数"),
            ("A层流失率", "A 层流失率"),
            ("A层累计消费占比", "A 层累计消费占比"),
            ("B层客户数文本", "B 层客户数"),
            ("C层客户数文本", "C 层客户数"),
            ("A层月费占比", "A 层当期月费占比"),
        ],
        page_key=p3,
    )
    v3 += [
        bar(
            oid("bar", p3, "seg_churn"),
            40,
            260,
            592,
            400,
            "价值分层",
            "流失率",
            "分层流失率",
            z=10,
        ),
        bar(
            oid("bar", p3, "seg_tenure"),
            664,
            260,
            592,
            400,
            "价值分层",
            "平均在网月数",
            "分层平均在网月数",
            z=11,
        ),
        bar(
            oid("bar", p3, "seg_arpu"),
            1288,
            260,
            592,
            400,
            "价值分层",
            "ARPU",
            "分层 ARPU",
            z=12,
        ),
        bar(
            oid("bar", p3, "seg_monthly"),
            40,
            690,
            900,
            350,
            "价值分层",
            "流失月费",
            "分层流失月费（元/月）",
            z=13,
        ),
        bar(
            oid("bar", p3, "seg_total"),
            964,
            690,
            916,
            350,
            "价值分层",
            "累计消费额",
            "分层累计消费额（元）",
            z=14,
        ),
    ]
    pages.append(page(p3, "03 价值分层", v3))

    # ---------------- 第 4 页：行动建议 ----------------
    p4 = "action"
    v4: list[dict] = [
        textbox(
            oid("tb", p4, "title"),
            40,
            24,
            1400,
            74,
            [("挽留行动建议", 24, True), ("按流失率与价值排序的行动清单，数字与 PDF 报告同源", 12, False)],
            z=0,
        ),
        textbox(
            oid("tb", p4, "actions"),
            40,
            120,
            912,
            700,
            [
                ("① 优先守住光纤 + 月付客户", 16, True),
                ("月付 × 光纤组合流失率 54.6%，是全表最高的单一组合，占流失月费池的比例最大。", 12, False),
                ("② 两年合约是唯一的结构性护城河", 16, True),
                ("两年合约流失率 2.8%，比月付（42.7%）低约 40 个百分点；把月付客户迁到一年/两年合约是最直接的降流失动作。", 12, False),
                ("③ 取消电子支票，推自动扣款", 16, True),
                ("电子支票流失率 45.3%，自动扣款合计仅 16.0%，相差约 2.8 倍。", 12, False),
                ("④ 新客前 6 个月是黄金窗口", 16, True),
                ("在网 0–6 个月流失率 54.3%，12 个月后降到 25% 以下；首年合约 + 主动关怀的投入回报最高。", 12, False),
                ("⑤ A 层客户只占 23.4%，却贡献 59.9% 累计消费", 16, True),
                ("A 层流失率 14.7% 最低但单体价值最高，任何 A 层流失都等价于多个 C 层客户；A 层当期月费占比 34.1%。", 12, False),
                ("⑥ 无网络服务客户不是安全区", 16, True),
                ("无网络服务流失率 7.4%，但两年合约 × 无网络仅 0.8%，说明低流失来自合约锁定而不是产品粘性。", 12, False),
            ],
            z=1,
        ),
        bar(
            oid("bar", p4, "compare"),
            972,
            120,
            908,
            700,
            "Contract",
            "流失月费",
            "各合同类型的流失月费敞口（元/月）",
            z=10,
        ),
        bar(
            oid("bar", p4, "seg_risk"),
            40,
            840,
            1840,
            200,
            "价值分层",
            "流失月费",
            "各价值分层的流失月费敞口（元/月）",
            z=11,
        ),
    ]
    pages.append(page(p4, "04 行动建议", v4))

    # 落盘：清掉旧页，重建
    pages_dir = REPORT_DIR / "definition" / "pages"
    if pages_dir.exists():
        for child in pages_dir.iterdir():
            if child.is_dir():
                import shutil

                shutil.rmtree(child)
    pages_dir.mkdir(parents=True, exist_ok=True)

    order = []
    for pid, page_json, visuals in pages:
        order.append(pid)
        pdir = pages_dir / pid
        (pdir / "visuals").mkdir(parents=True, exist_ok=True)
        (pdir / "page.json").write_text(
            json.dumps(page_json, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        for vname, vis in visuals.items():
            vdir = pdir / "visuals" / vname
            vdir.mkdir(parents=True, exist_ok=True)
            (vdir / "visual.json").write_text(
                json.dumps(vis, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
            )
        print(f"[report] {page_json['displayName']}: {len(visuals)} 个视觉对象")

    pages_json = {
        "$schema": PAGES_SCHEMA,
        "pageOrder": order,
        "activePageName": order[0],
    }
    (pages_dir / "pages.json").write_text(
        json.dumps(pages_json, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"[report] 共 {len(order)} 页 → {pages_dir.relative_to(ROOT)}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--report", action="store_true", help="只生成报表页")
    ap.add_argument("--model", action="store_true", help="只生成语义模型度量")
    args = ap.parse_args()
    do_model = args.model or not args.report
    do_report = args.report or not args.model
    if do_model:
        build_model()
        write_dax_library()
    if do_report:
        build_report()


if __name__ == "__main__":
    main()
