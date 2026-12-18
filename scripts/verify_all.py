"""一键回归：把「这项目还跑得起来吗」压缩成一条命令。

    python -m scripts.verify_all

按顺序做四件事，任何一步失败都会继续跑完后面几步（便于一次看全问题），
最后把结论写进 reports/docs/verification_report.md：

1. 原始数据指纹    —— 只读文件是否被改过（SHA-256 与阶段一基线比对）
2. 自动化测试      —— pytest 全量（含数据/模型/数据库/应用/导出/ROI/文档一致性）
3. 应用冒烟        —— AppTest 跑七个页面 + 批量打分
4. 产物体检        —— PDF 页数、模型文件、架构图、24 条 SQL 结果、风险名单、
                      指标口径字典是否过期、Power BI 施工物阈值与验收真值

第 5 件事是汇总输出（通过项 / 失败项 / 各步耗时 / 失败详情）。

为什么不用 CI：这是本地作品集项目，评审者更可能直接敲一条命令看结果。
"""
from __future__ import annotations

import re
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "reports" / "docs" / "verification_report.md"
PY = sys.executable

rows: list[tuple[str, str, str, float, str]] = []  # 步骤 / 结果 / 摘要 / 耗时 / 备注


def _run(args: list[str], timeout: int = 900) -> tuple[bool, str, float]:
    t0 = time.time()
    proc = subprocess.run(
        args, cwd=str(ROOT), capture_output=True, text=True,
        encoding="utf-8", errors="replace", timeout=timeout,
    )
    return proc.returncode == 0, (proc.stdout or "") + (proc.stderr or ""), time.time() - t0


def _tail(text: str, n: int = 3) -> str:
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    return " / ".join(lines[-n:])[:300]


def step_raw_fingerprint() -> None:
    sys.path.insert(0, str(ROOT))
    from src.data import load_data  # 延迟导入，避免环境问题影响其它步骤

    t0 = time.time()
    try:
        info = load_data.verify_raw()
        ok = bool(
            info["sha256_match"] and info["columns_match"]
            and info["rows"] == 7043 and info["cols"] == 21
        )
        detail = f"行×列 {info['rows']}×{info['cols']}；SHA-256 前缀 {info['sha256'][:12]}…"
    except Exception as exc:  # noqa: BLE001
        ok, detail = False, f"{type(exc).__name__}: {exc}"
    rows.append(("原始数据指纹", "通过" if ok else "失败", detail, time.time() - t0, ""))


def step_pytest() -> None:
    # 用 junitxml 拿准确用例数：-q 的输出在重定向时可能没有汇总行，别依赖它
    xml_path = ROOT / "reports" / "docs" / "_pytest_result.xml"
    ok, out, sec = _run([
        PY, "-m", "pytest", "tests", "-q", "-p", "no:warnings", "--tb=line",
        f"--junitxml={xml_path}",
    ])
    n_tests = n_fail = n_skip = 0
    if xml_path.exists():
        import xml.etree.ElementTree as ET

        root = ET.parse(xml_path).getroot()
        suite = root if root.tag == "testsuite" else root.find("testsuite")
        if suite is not None:
            n_tests = int(suite.get("tests", 0))
            n_fail = int(suite.get("failures", 0)) + int(suite.get("errors", 0))
            n_skip = int(suite.get("skipped", 0))
        xml_path.unlink(missing_ok=True)
    summary = f"{n_tests} 条：{n_tests - n_fail - n_skip} 通过"
    if n_skip:
        summary += f" / {n_skip} 跳过（多为 MySQL 未启动）"
    if n_fail:
        summary += f" / {n_fail} 失败"
    rows.append(("自动化测试 pytest", "通过" if ok else "失败", summary, sec,
                 "" if ok else _tail(out, 4)))


def step_smoke() -> None:
    ok, out, sec = _run([PY, "scripts/smoke_test_app.py"])
    m = re.search(r"结果：(\d+)/(\d+) 项通过", out)
    detail = f"{m.group(1)}/{m.group(2)} 项通过" if m else _tail(out, 2)
    rows.append(("应用冒烟（7 页 + 打分）", "通过" if ok else "失败", detail, sec,
                 "" if ok else _tail(out, 4)))


def step_artifacts() -> None:
    t0 = time.time()
    checks: list[tuple[str, bool, str]] = []

    pdf = ROOT / "reports" / "客户流失分析报告.pdf"
    if pdf.exists():
        pages = len(re.findall(rb"/Type\s*/Page[^s]", pdf.read_bytes()))
        checks.append(("PDF 报告", pages == 10 and pdf.stat().st_size > 500_000,
                       f"{pages} 页 / {pdf.stat().st_size / 1024:.0f} KB"))
    else:
        checks.append(("PDF 报告", False, "未生成"))

    model = ROOT / "models" / "churn_model.pkl"
    checks.append(("模型文件", model.exists() and model.stat().st_size > 100_000,
                   f"{model.stat().st_size / 1024:.0f} KB" if model.exists() else "缺失"))

    arch = ROOT / "reports" / "figures" / "00_architecture.png"
    checks.append(("架构图", arch.exists() and arch.stat().st_size > 100_000,
                   f"{arch.stat().st_size // 1024} KB" if arch.exists() else "缺失"))

    sql_csv = list((ROOT / "reports" / "sql_results").glob("*.csv"))
    checks.append(("SQL 结果", len(sql_csv) == 24, f"{len(sql_csv)} 条"))

    risk = list((ROOT / "reports" / "risk_list").glob("客户流失风险名单_*.xlsx"))
    checks.append(("风险名单", bool(risk), risk[0].name if risk else "缺失"))

    # 口径字典：必须与代码现算逐字一致（文档不再是需要人工同步的副本）
    try:
        sys.path.insert(0, str(ROOT))
        from scripts.build_metrics_dictionary import build_text

        dict_path = ROOT / "docs" / "metrics_dictionary.md"
        fresh = dict_path.exists() and dict_path.read_text(encoding="utf-8") == build_text()
        checks.append(("口径字典", fresh,
                       "与现算一致" if fresh else "已过期（重跑 build_metrics_dictionary）"))
    except Exception as exc:  # noqa: BLE001
        checks.append(("口径字典", False, f"校验失败 {type(exc).__name__}"))

    # Power BI 施工物：DAX 分层阈值与施工单验收真值必须和数据同源
    try:
        dax = (ROOT / "powerbi" / "measures.dax").read_text(encoding="utf-8")
        sheet = (ROOT / "docs" / "powerbi_pages_build_sheet.md").read_text(encoding="utf-8")
        import pandas as pd

        df = pd.read_csv(ROOT / "data" / "processed" / "churn_clean.csv", usecols=["TotalCharges"])
        n_a = int((df["TotalCharges"] > 4000).sum())
        n_b = int(((df["TotalCharges"] > 1500) & (df["TotalCharges"] <= 4000)).sum())
        n_c = int((df["TotalCharges"] <= 1500).sum())
        ok_pbi = ("1500" in dax and "4000" in dax
                  and all(f"{n:,}" in sheet for n in (n_a, n_b, n_c)))
        checks.append(("Power BI 施工物", ok_pbi,
                       f"A/B/C 验收真值 {n_a:,}/{n_b:,}/{n_c:,} 与 DAX、施工单一致"
                       if ok_pbi else "DAX 阈值或施工单真值与数据不一致"))
    except Exception as exc:  # noqa: BLE001
        checks.append(("Power BI 施工物", False, f"校验失败 {type(exc).__name__}"))

    # Power BI 看板：pbip 文本工程必须真的是 4 页、且视觉对象引用的度量都存在
    try:
        import json

        pbip = ROOT / "powerbi" / "pbip"
        pages_dir = pbip / "churn_dashboard.Report" / "definition" / "pages"
        pages_json = json.loads((pages_dir / "pages.json").read_text(encoding="utf-8"))
        page_ids = pages_json["pageOrder"]
        visuals = 0
        for pid in page_ids:
            visuals += len(list((pages_dir / pid / "visuals").glob("*/visual.json")))
        tmdl = (pbip / "churn_dashboard.SemanticModel" / "definition" / "tables"
                / "churn_clean.tmdl").read_text(encoding="utf-8")
        measures = set(re.findall(r"^\tmeasure ([^=]+?) =", tmdl, re.M))
        referenced: set[str] = set()
        for vf in pages_dir.glob("*/visuals/*/visual.json"):
            referenced |= set(re.findall(r'"Property":\s*"([^"]+)"', vf.read_text(encoding="utf-8")))
        used_measures = {m for m in referenced if m in measures}
        pbix = ROOT / "powerbi" / "churn_dashboard.pbix"
        ok_pbip = (
            len(page_ids) == 4
            and visuals >= 25
            and {"流失率", "月度收入", "A层流失率"} <= measures
            and len(used_measures) >= 10
            and pbix.exists()
            and pbix.stat().st_size > 400_000
        )
        checks.append((
            "Power BI 看板",
            ok_pbip,
            f"{len(page_ids)} 页 / {visuals} 个视觉对象 / {len(measures)} 条度量 / "
            f"pbix {pbix.stat().st_size // 1024 if pbix.exists() else 0} KB",
        ))
    except Exception as exc:  # noqa: BLE001
        checks.append(("Power BI 看板", False, f"校验失败 {type(exc).__name__}"))

    bad = [name for name, ok, _ in checks if not ok]
    detail = "；".join(f"{name} {info}" for name, ok, info in checks if ok)
    rows.append(("产物体检", "通过" if not bad else "失败", detail or "全部缺失",
                 time.time() - t0, "；".join(f"{n} 异常" for n in bad)))


def write_report(total_sec: float) -> bool:
    all_ok = all(r[1] == "通过" for r in rows)
    lines = [
        "# 一键回归验证报告",
        "",
        f"> 生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}　"
        f"总耗时：{total_sec:.1f} 秒",
        f"> 执行命令：`python -m scripts.verify_all`　"
        f"结论：**{'全部通过' if all_ok else '存在失败项'}**",
        "",
        "| 步骤 | 结果 | 摘要 | 耗时 |",
        "| --- | --- | --- | --- |",
    ]
    for name, status, detail, sec, _ in rows:
        lines.append(f"| {name} | {status} | {detail} | {sec:.1f}s |")
    problems = [(n, note) for n, s, _, _, note in rows if s != "通过" and note]
    if problems:
        lines += ["", "## 失败详情", ""]
        for name, note in problems:
            lines += [f"**{name}**：`{note}`", ""]
    lines += [
        "",
        "> 说明：本报告由脚本自动生成，覆盖「数据没被改过 → 测试全绿 → 应用能跑 → 交付物在」四关。",
        "> 想看更细的分层测试结果，见 `reports/docs/test_report.md`。",
        "",
    ]
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text("\n".join(lines), encoding="utf-8")
    return all_ok


def main() -> int:
    t0 = time.time()
    print("=" * 52)
    print("一键回归：数据 → 测试 → 应用 → 产物")
    print("=" * 52)

    for fn in (step_raw_fingerprint, step_pytest, step_smoke, step_artifacts):
        fn()
        name, status, detail, sec, _ = rows[-1]
        print(f"[{status}] {name:<16} {sec:6.1f}s  {detail[:80]}")

    ok = write_report(time.time() - t0)
    print("-" * 52)
    print(f"总耗时 {time.time() - t0:.1f}s　结论：{'全部通过' if ok else '存在失败项'}")
    print(f"报告：{REPORT}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
