"""把 Power BI 导出的四页 PDF 渲染成 PNG 证据图（150 dpi）。

用法：python -m scripts.render_powerbi_pdf
输入：reports/powerbi/churn_dashboard_4pages.pdf
输出：reports/powerbi/page{1..4}_<页名>.png
"""
from __future__ import annotations

from pathlib import Path

import pymupdf

ROOT = Path(__file__).resolve().parents[1]
PDF = ROOT / "reports" / "powerbi" / "churn_dashboard_4pages.pdf"
NAMES = ("page1_01_总览", "page2_02_结构与交叉", "page3_03_价值分层", "page4_04_行动建议")
DPI = 150


def main() -> None:
    doc = pymupdf.open(PDF)
    if len(doc) != len(NAMES):
        raise SystemExit(f"PDF 页数 {len(doc)} 与预期 {len(NAMES)} 不符，先确认导出的看板是 4 页")
    for page, name in zip(doc, NAMES):
        out = PDF.parent / f"{name}.png"
        pix = page.get_pixmap(dpi=DPI)
        pix.save(out)
        print(f"saved: {out.relative_to(ROOT)} ({pix.width}x{pix.height})")


if __name__ == "__main__":
    main()
