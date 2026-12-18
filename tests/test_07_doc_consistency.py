"""文档数字与数据真值的一致性守卫。

为什么加这组测试：同一个指标会同时出现在 README、PDF 报告、Streamlit 页面、
面试问答、Power BI 施工单里，改一次口径要同步五六处。历史上真实发生过三类事故：

1. 「价值分层」两套切分阈值并存：应用用 TotalCharges 1000/4000，报告用 1500/4000，
   于是 B 层一会儿 2,491 人、一会儿 1,723 人，同一份交付物自相矛盾。
2. 「捕获 71.4%」被当成客户召回率，实际那是月费捕获率，客户召回是 68.4%。
3. 「测试 27 条」这个数字在五个文件里各写一遍，加测试后没人同步。

这组测试不做 mock，全部从真实产物（清洗数据 / eval_metrics.json / SQL 结果 CSV /
markdown 文档）出发：数据变了或文档没跟上，测试就红。口径漂移会在提交前暴露，
而不是等面试官翻开 PDF 才发现。
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
README = ROOT / "README.md"
DOCS = ROOT / "docs"
TESTS = ROOT / "tests"
SQL_RESULTS = ROOT / "reports" / "sql_results"
PDF = ROOT / "reports" / "客户流失分析报告.pdf"

# 价值分层的唯一口径：累计消费 TotalCharges 切三档（与 src/analysis/eda.py、报告、施工单一致）
VALUE_BINS = (-1, 1500, 4000, float("inf"))
VALUE_LABELS = ("C", "B", "A")


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def _docs_texts() -> dict[str, str]:
    return {p.name: _read(p) for p in sorted(DOCS.glob("*.md"))}


def _value_counts(df: pd.DataFrame) -> dict[str, int]:
    seg = pd.cut(df["TotalCharges"], bins=VALUE_BINS, labels=VALUE_LABELS)
    return {k: int(v) for k, v in seg.value_counts().items()}


def _tokens(text: str) -> list[float]:
    """抽出文本里所有数字（含千分位与百分数），用于容差比对。"""
    out = []
    for raw in re.findall(r"\d[\d,]*(?:\.\d+)?", text):
        try:
            out.append(float(raw.replace(",", "")))
        except ValueError:
            continue
    return out


def _has_number(text: str, value: float) -> bool:
    """文档允许四舍五入展示，因此按每个数字自身的小数位给容差。"""
    for tok_raw, tok in zip(re.findall(r"\d[\d,]*(?:\.\d+)?", text), _tokens(text)):
        decimals = len(tok_raw.split(".")[1]) if "." in tok_raw else 0
        tol = 10 ** (-decimals) * 0.6 + 1e-9
        if abs(tok - value) <= tol:
            return True
    return False


# ---------------------------------------------------------------- 基础指标

def test_readme_headline_numbers_match_data(clean_df):
    """README 里的规模、流失率、模型指标必须能由数据与评测结果复算出来。"""
    text = _read(README)
    metrics = json.loads((ROOT / "models" / "eval_metrics.json").read_text(encoding="utf-8"))

    expected = {
        "客户总数": len(clean_df),
        "流失人数": int(clean_df["ChurnFlag"].sum()),
        "流失率%": clean_df["ChurnFlag"].mean() * 100,
        "ROC-AUC": metrics["roc_auc"],
        "PR-AUC": metrics["pr_auc"],
        "精确率": metrics["precision"],
        "召回率": metrics["recall"],
        "测试集": metrics["n_test"],
    }
    missing = [f"{k}≈{v:.4g}" for k, v in expected.items() if not _has_number(text, v)]
    assert not missing, f"README 中缺少或写错：{missing}"


def test_readme_recall_not_confused_with_revenue_capture():
    """客户召回率（68.4%）和月费捕获率（71.4%）是两个数，正文必须分别标注。"""
    text = _read(README)
    metrics = json.loads((ROOT / "models" / "eval_metrics.json").read_text(encoding="utf-8"))
    recall_pct = f"{metrics['recall'] * 100:.1f}%"
    capture_pct = f"{metrics['revenue_capture'] * 100:.1f}%"
    assert recall_pct != capture_pct
    assert recall_pct in text, f"README 未写客户召回率 {recall_pct}"
    # 捕获率前必须出现「捕获」二字，避免被当成召回
    assert re.search(r"捕获[^。\n]{0,12}" + re.escape(capture_pct), text), \
        f"README 里 {capture_pct} 必须明确标注为捕获率，不能与召回混用"


def test_readme_full_pool_roi_matches_simulator(clean_df):
    """README 头部的全量口径收益（触达/命中/期望挽回）必须能由模型复算。

    这条防的坑：把测试集 1,409 人的 7.0 万当成全量 7,043 人的收益来写——
    两者差 5 倍，是这类项目最容易被面试官抓的口径问题。
    """
    meta = json.loads((ROOT / "models" / "model_meta.json").read_text(encoding="utf-8"))
    thr = float(meta["threshold"])
    from src.app.data import score_frame

    scored = score_frame(clean_df)
    touched = scored[scored["ChurnProbability"] >= thr]
    n_touch = len(touched)
    n_hit = int((touched["ChurnFlag"] == 1).sum())
    expected_recover = float((touched["ChurnProbability"] * touched["MonthlyCharges"] * 12).sum()) * 0.30

    text = _read(README)
    assert f"{n_touch:,}" in text, f"README 未写全量触达 {n_touch:,} 人"
    assert f"{n_hit:,}" in text, f"README 未写全量命中 {n_hit:,} 人"
    assert _has_number(text, expected_recover / 10_000), \
        f"README 未写全量期望挽回 {expected_recover / 10_000:.1f} 万"


# ---------------------------------------------------------------- 价值分层口径

def test_value_segment_single_source_of_truth():
    """应用与 EDA 的分层阈值必须一致；1000/4000 是已废弃的历史口径。"""
    for path in (ROOT / "src" / "app" / "data.py", ROOT / "src" / "analysis" / "eda.py"):
        src = _read(path)
        assert "1500" in src and "4000" in src, f"{path.name} 未使用 1500/4000 切分"


def test_value_segment_counts_in_build_sheet(clean_df):
    """Power BI 施工单的验收真值必须等于当前数据的实际分层人数。"""
    sheet = _read(DOCS / "powerbi_pages_build_sheet.md")
    c = _value_counts(clean_df)
    triple = f"{c['A']:,} / {c['B']:,} / {c['C']:,}"
    assert triple in sheet, f"施工单验收真值应为 A/B/C = {triple}"


def test_no_stale_segment_numbers_in_docs():
    """2,491 / 2,904 是废弃的 1000/4000 口径产物，对外文档不能再出现。"""
    stale = ("2,491", "2,904")
    offenders: dict[str, list[str]] = {}
    for name, text in _docs_texts().items():
        hit = [s for s in stale if s in text]
        if hit:
            offenders[name] = hit
    hit = [s for s in stale if s in _read(README)]
    if hit:
        offenders["README.md"] = hit
    assert not offenders, f"发现旧口径残留：{offenders}"


def test_sql_results_match_dataframe(clean_df):
    """SQL 结果 CSV 与 pandas 复算必须一致，证明 SQL 层没写错 join。"""
    files = {
        "B": SQL_RESULTS / "02_customer_analysis__08_收入贡献_按客户价值分层.csv",
        "C": SQL_RESULTS / "03_churn_analysis__12_客户价值分层流失情况.csv",
    }
    for path in files.values():
        if not path.exists():
            pytest.skip(f"缺 {path.name}，先跑 scripts/run_sql_analysis.py")
    counts = _value_counts(clean_df)
    for path in files.values():
        df = pd.read_csv(path, encoding="utf-8-sig")
        col = df.columns[0]
        for key in ("B", "C"):
            row = df[df[col].astype(str).str.startswith(key)]
            assert len(row) == 1, f"{path.name} 中找不到 {key} 档"
            assert int(row.iloc[0, 1]) == counts[key], \
                f"{path.name} 的 {key} 档人数与数据不符"


# ---------------------------------------------------------------- 其他关键口径

def test_demo_script_numbers_reachable(clean_df):
    """演示脚本里点名的百分比必须能从数据复算，避免口播数字失真。"""
    demo = _read(DOCS / "demo_script.md")
    facts = {
        "月付流失率": clean_df.loc[clean_df["Contract"] == "Month-to-month", "ChurnFlag"].mean(),
        "两年合约流失率": clean_df.loc[clean_df["Contract"] == "Two year", "ChurnFlag"].mean(),
        "光纤流失率": clean_df.loc[
            clean_df["InternetService"] == "Fiber optic", "ChurnFlag"].mean(),
        "电子支票流失率": clean_df.loc[
            clean_df["PaymentMethod"] == "Electronic check", "ChurnFlag"].mean(),
        "新客6月内流失率": clean_df.loc[clean_df["tenure"] <= 6, "ChurnFlag"].mean(),
    }
    missing = [f"{k}≈{v:.1%}" for k, v in facts.items() if f"{v * 100:.1f}%" not in demo]
    assert not missing, f"演示脚本里这些数字对不上数据：{missing}"

    # 「覆盖 71%」是月费捕获率的数值，不能当成客户覆盖率写进简历/口播
    bullets = _read(DOCS / "resume_bullets.md")
    assert not re.search(r"覆盖\s*约?\s*71%", demo + bullets), \
        "客户覆盖率写成了 71%——71.4% 是月费捕获率，客户召回是 68.4% / 全量覆盖 71.5%"
    assert "68.4%" in bullets, "简历要点里应写明测试集客户召回 68.4%"


def _collected_test_count() -> int:
    """真实收集到的用例数（含 parametrize 展开），比数 def 可靠。"""
    import subprocess
    import sys

    proc = subprocess.run(
        [sys.executable, "-m", "pytest", "--collect-only", "-q", str(TESTS)],
        capture_output=True, text=True, cwd=str(ROOT), timeout=300,
    )
    text = proc.stdout + proc.stderr
    # pytest -q 的 --collect-only 会逐文件打印「路径: 条数」，直接求和最稳
    per_file = re.findall(r"^(\S+\.py):\s+(\d+)\s*$", text, re.M)
    if per_file:
        return sum(int(n) for _, n in per_file)
    for pattern in (r"(\d+)\s+tests?\s+collected", r"collected\s+(\d+)\s+items?"):
        hit = re.search(pattern, text)
        if hit:
            return int(hit.group(1))
    raise AssertionError(f"无法从 --collect-only 输出解析用例数：{text[-400:]}")


def test_documented_test_count_matches_actual():
    """README / 演示脚本里写的测试条数必须等于实际收集到的用例数。"""
    n = _collected_test_count()
    for name, text in (("README.md", _read(README)),
                       ("docs/demo_script.md", _read(DOCS / "demo_script.md"))):
        assert f"{n} 条" in text or f"{n}/" in text, \
            f"{name} 未写对测试条数，应为 {n}"


def test_report_artifacts_exist():
    """交付物必须真实存在，且 PDF 正文的关键数字必须来自计算而非写死。

    PDF 无法在这里抽文字（没装 pypdf），所以反过来守：只要源码里出现被写死的
    结论数字，就说明有人把 f-string 换回了常量，测试直接红。
    """
    if not PDF.exists():
        pytest.skip("PDF 报告未生成（python -m src.report.build_report）")
    assert PDF.stat().st_size > 500_000, "PDF 体积异常，可能生成失败"
    assert (ROOT / "reports" / "figures" / "00_architecture.png").stat().st_size > 100_000
    assert (ROOT / "models" / "churn_model.pkl").stat().st_size > 100_000

    src = _read(ROOT / "src" / "report" / "build_report.py")
    assert "eda_facts.json" in src, "报告应读取 EDA 留痕取分层/分群真值"
    assert "worst_rate" in src and "best_rate" in src, "交叉组合极值应现算"
    for stale in ("1,648 人，占 23.4%", "流失率 54.6%", "四群流失率分别为 25%"):
        assert stale not in src, f"报告正文仍有写死的数字：{stale}"
    # 执行摘要与第 2 节（合同/付款/网络/在网时长）也不再允许写死
    assert "contract_rate" in src and "pay_rate" in src and "net_rate" in src, \
        "合同/付款/网络三类流失率应现算"
    assert "tenure_curve" in src, "在网时长分箱曲线应取自 eda_facts.json"
    assert "auto_rate" in src, "自动扣款合计流失率应现算，不能手写"
    for stale in ("月付 42.7%", "两年 2.8%", "月付客户流失率 42.7%",
                  "在网 0–5 个月流失率 54.3%", "电子支票 45.3%", "光纤客户流失 41.9%",
                  "77.3% 真实流失", "是自动扣款的 2.7 倍", "手写 15 倍"):
        assert stale not in src, f"报告正文仍有写死的数字：{stale}"

    # README 里的图数必须与 figures 目录实际文件数一致
    figs = sorted(p.name for p in (ROOT / "reports" / "figures").glob("*.png"))
    eda = [f for f in figs if f[:2].isdigit() and 1 <= int(f[:2]) <= 11]
    model = [f for f in figs if f[:2].isdigit() and 12 <= int(f[:2]) <= 18]
    readme = _read(ROOT / "README.md")
    assert f"{len(eda)} 张 EDA 图" in readme, f"README 的 EDA 图数应为 {len(eda)}"
    assert f"{len(model)} 张建模图" in readme, f"README 的建模图数应为 {len(model)}"

    # 指标口径字典：必须存在，且与代码现算结果逐字一致（漂了就说明有人手改了字典或改了口径没重生成）
    from scripts.build_metrics_dictionary import build_text

    dict_path = DOCS / "metrics_dictionary.md"
    assert dict_path.exists(), "缺少 docs/metrics_dictionary.md（python -m scripts.build_metrics_dictionary）"
    assert _read(dict_path) == build_text(), \
        "口径字典已过期：改了口径请重跑 python -m scripts.build_metrics_dictionary"


# ---------------------------------------------------------------- Power BI 看板

PBIP = ROOT / "powerbi" / "pbip"
PBIP_PAGES = PBIP / "churn_dashboard.Report" / "definition" / "pages"
PBIP_TMDL = PBIP / "churn_dashboard.SemanticModel" / "definition" / "tables" / "churn_clean.tmdl"
PBIX = ROOT / "powerbi" / "churn_dashboard.pbix"
PBI_EVIDENCE = ROOT / "reports" / "powerbi"


def test_pbip_report_has_four_pages():
    """PBIP 报表必须是 4 页、每页都有视觉对象（防止生成器退化成空页）。"""
    pages = json.loads(_read(PBIP_PAGES / "pages.json"))
    ids = pages["pageOrder"]
    assert len(ids) == 4, f"PBIP 报表页数应为 4，实际 {len(ids)}"
    assert pages["activePageName"] == ids[0]
    for pid in ids:
        page = json.loads(_read(PBIP_PAGES / pid / "page.json"))
        assert page["displayName"].strip(), "页面缺少中文标题"
        visuals = list((PBIP_PAGES / pid / "visuals").glob("*/visual.json"))
        assert len(visuals) >= 4, f"{page['displayName']} 只有 {len(visuals)} 个视觉对象"


def test_pbip_measures_resolve_to_tmdl():
    """PBIP 视觉对象引用的度量必须都在 TMDL 里定义，否则打开就是空图。"""
    tmdl = _read(PBIP_TMDL)
    measures = set(re.findall(r"^\tmeasure ([^=]+?) =", tmdl, re.M))
    assert {"客户总数", "流失客户数", "流失率", "月度收入", "流失月费", "ARPU"} <= measures
    assert len(measures) >= 20, f"TMDL 度量只有 {len(measures)} 条"

    props: set[str] = set()
    for vf in PBIP_PAGES.glob("*/visuals/*/visual.json"):
        props |= set(re.findall(r'"Property":\s*"([^"]+)"', _read(vf)))
    used = {p for p in props if p in measures}
    assert len(used) >= 10, f"视觉对象实际只用到 {len(used)} 条度量，看板可能没接上模型"


def test_pbip_action_text_matches_data(clean_df: pd.DataFrame):
    """看板行动页的文案数字必须等于数据现算值。

    这条防的坑：文案里曾写「在网 0–6 个月流失率 54.3%」，而 54.3% 是 **0–5 个月**，
    0–6 个月（1,481 人）实际 52.9%。一个月之差，数字差 1.4 个百分点。
    """
    young6 = clean_df[clean_df["tenure"] <= 6]
    expected = young6["ChurnFlag"].mean() * 100
    text = "".join(_read(p) for p in PBIP_PAGES.glob("*/visuals/*/visual.json"))
    assert f"0–6 个月流失率 {expected:.1f}%" in text, \
        f"行动页 0–6 个月流失率应为 {expected:.1f}%"
    # 交叉/合同/付款三类口号也必须是现算值
    fiber_mtm = clean_df[(clean_df["Contract"] == "Month-to-month")
                         & (clean_df["InternetService"] == "Fiber optic")]
    assert f"月付 × 光纤组合流失率 {fiber_mtm['ChurnFlag'].mean() * 100:.1f}%" in text


def test_dax_library_generated_from_same_source():
    """powerbi/measures.dax 必须由 build_pbip 生成，不能手写另一套命名。

    历史坑：这份文件曾手写成「流失客户月度收入 / A-高价值」，而模型里叫
    「流失月费 / A 高价值」，照抄进 Power BI 直接报找不到列。
    """
    from scripts.build_pbip import dax_text

    path = ROOT / "powerbi" / "measures.dax"
    assert path.exists(), "缺少 powerbi/measures.dax"
    assert _read(path) == dax_text(), \
        "measures.dax 已过期：请跑 python -m scripts.build_pbip --model 重新生成"


def test_pbi_deliverables_exist():
    """pbix / pbit / pdf / 四页截图都要在，且 pbix 明显是 4 页版（体积 > 380KB）。"""
    for name in ("churn_dashboard.pbix", "churn_dashboard_4pages.pbit"):
        path = ROOT / "powerbi" / name
        assert path.exists(), f"缺少 {name}"
    assert PBIX.stat().st_size > 380_000, "pbix 体积异常，可能还是单页旧版"
    pdf = PBI_EVIDENCE / "churn_dashboard_4pages.pdf"
    assert pdf.exists() and pdf.stat().st_size > 300_000
    pngs = sorted(p for p in PBI_EVIDENCE.glob("page*_*.png") if p.name != "page1_当前状态_20261218.png")
    assert len(pngs) >= 4, f"四页截图不足：{[p.name for p in pngs]}"


