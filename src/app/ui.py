"""统一的视觉层：设计令牌 + 全局 CSS + 可复用组件。

为什么要单独一层：
1. Streamlit 默认样式像"内部工具"，一页一个样子；这里把颜色、字号、圆角、
   阴影、间距收敛成一套令牌，所有页面只引用令牌，视觉自然统一。
2. 卡片、标题、空状态用 HTML 组件实现，不受 Streamlit 版本升级影响（比
   去改 st.metric 的 class 更稳）。
3. 图表统一走 style_fig()，坐标轴、网格、字体、悬浮框全站一致。

设计基调：中性偏冷的商务蓝，白卡片 + 细边框 + 极浅阴影，不用渐变堆装饰。
"""
from __future__ import annotations

from typing import Iterable, Sequence

import plotly.graph_objects as go
import streamlit as st

# --------------------------------------------------------------------------- 令牌
BRAND = "#2563EB"
BRAND_DARK = "#1D4ED8"
BRAND_SOFT = "#EFF4FF"
INK = "#16202E"
MUTED = "#66738A"
LINE = "#E4E9F2"
SURFACE = "#FFFFFF"
CANVAS = "#F5F7FB"
SUCCESS = "#0F9D76"
WARNING = "#B7791F"
DANGER = "#D14343"

# 图表语义色（与报告、BI 看板保持一致）
COLOR_CHURN = "#D9584C"
COLOR_STAY = "#3F6E9E"
COLOR_ACCENT = "#E0A044"

FONT_STACK = ('"Inter", "Segoe UI", "Microsoft YaHei", "PingFang SC", '
              '"Hiragino Sans GB", system-ui, -apple-system, sans-serif')

GLOBAL_CSS = """
<style>
/* ---------------------------------------------------------------- 基础 */
:root {
  --brand: #2563EB;
  --brand-dark: #1D4ED8;
  --brand-soft: #EFF4FF;
  --ink: #16202E;
  --muted: #66738A;
  --line: #E4E9F2;
  --surface: #FFFFFF;
  --canvas: #F5F7FB;
  --radius: 14px;
  --shadow-sm: 0 1px 2px rgba(16, 24, 40, .04), 0 1px 3px rgba(16, 24, 40, .06);
  --shadow-md: 0 1px 2px rgba(16, 24, 40, .04), 0 12px 28px -16px rgba(16, 24, 40, .28);
}

html, body, .stApp, [data-testid="stAppViewContainer"] {
  background: var(--canvas);
  color: var(--ink);
  -webkit-font-smoothing: antialiased;
}
/* Streamlit 默认用 Source Sans Pro，中文会掉到浏览器默认字体。
   这里统一字体栈：拉丁走 Inter/Segoe UI，中文落 Microsoft YaHei。 */
.stApp, .stApp p, .stApp span, .stApp div, .stApp label, .stApp li,
.stApp td, .stApp th, .stApp input, .stApp textarea, .stApp select, .stApp button,
.stApp h1, .stApp h2, .stApp h3, .stApp h4, .stApp h5, .stApp h6,
[data-testid="stMarkdownContainer"], [data-testid="stMarkdownContainer"] * {
  font-family: "Inter", "Segoe UI", "Microsoft YaHei", "PingFang SC",
               "Hiragino Sans GB", system-ui, -apple-system, sans-serif;
}
/* 图标字体不能被覆盖，否则会显示成文字 */
[data-testid="stIconMaterial"], .material-symbols-rounded, .material-icons,
[data-testid="stExpanderToggleIcon"] {
  font-family: "Material Symbols Rounded", "Material Icons" !important;
}

/* 去掉 Streamlit 自带的顶栏装饰与菜单，页面更像产品而不是工具 */
[data-testid="stHeader"] { background: transparent; height: 0; }
[data-testid="stToolbar"] { display: none; }
[data-testid="stDecoration"] { display: none; }
#MainMenu, footer { visibility: hidden; }
[data-testid="stStatusWidget"] { display: none; }

.block-container, [data-testid="stMainBlockContainer"] {
  padding: 1.6rem 2.4rem 3.2rem;
  max-width: 1360px;
}

/* ---------------------------------------------------------------- 字体层级 */
h1, h2, h3, h4 { color: var(--ink); font-weight: 650; letter-spacing: -.01em; }
h1 { font-size: 1.72rem !important; line-height: 1.28; margin: 0 0 .2rem; }
h2 { font-size: 1.24rem !important; margin: 1.9rem 0 .7rem; }
h3 { font-size: 1.04rem !important; margin: 1.3rem 0 .5rem; font-weight: 620; }
p, li, .stMarkdown p { font-size: .945rem; line-height: 1.72; color: #2C3646; }
[data-testid="stCaptionContainer"] p, .stCaption p {
  color: var(--muted) !important; font-size: .82rem !important; line-height: 1.6;
}
hr { border-color: var(--line) !important; margin: 1.1rem 0; }
a { color: var(--brand); text-decoration: none; }
a:hover { text-decoration: underline; }
strong { font-weight: 650; color: var(--ink); }

/* ---------------------------------------------------------------- 页头 */
.app-header { margin: 0 0 1.25rem; padding: 1.25rem 1.5rem 1.35rem;
  background: var(--surface); border: 1px solid var(--line); border-radius: 18px;
  box-shadow: var(--shadow-sm); position: relative; overflow: hidden; }
.app-header::after { content: ""; position: absolute; inset: 0 auto 0 0; width: 4px;
  background: linear-gradient(180deg, #2563EB, #5B8DEF); }
.app-eyebrow { font-size: .76rem; font-weight: 650; letter-spacing: .12em;
  text-transform: uppercase; color: var(--brand); margin-bottom: .35rem; }
.app-header h1 { font-size: 1.62rem !important; margin: 0; }
.app-sub { color: var(--muted); font-size: .92rem; line-height: 1.65; margin-top: .45rem;
  max-width: 78ch; }
.app-chips { display: flex; flex-wrap: wrap; gap: .45rem; margin-top: .85rem; }
.chip { display: inline-flex; align-items: center; gap: .35rem; padding: .22rem .6rem;
  border-radius: 999px; background: var(--brand-soft); color: var(--brand-dark);
  font-size: .76rem; font-weight: 600; border: 1px solid #DCE7FF; white-space: nowrap; }
.chip.gray { background: #F2F4F8; color: #4A5568; border-color: #E4E9F2; }

/* ---------------------------------------------------------------- KPI 卡片 */
.kpi-grid { display: grid; gap: .85rem; margin: .2rem 0 .4rem; }
.kpi-card { background: var(--surface); border: 1px solid var(--line); border-radius: var(--radius);
  padding: .95rem 1.05rem; box-shadow: var(--shadow-sm); position: relative;
  transition: box-shadow .18s ease, transform .18s ease; }
.kpi-card:hover { box-shadow: var(--shadow-md); transform: translateY(-1px); }
.kpi-label { font-size: .78rem; color: var(--muted); font-weight: 560; letter-spacing: .01em;
  display: flex; align-items: center; gap: .3rem; }
.kpi-value { font-size: 1.62rem; font-weight: 680; color: var(--ink); line-height: 1.25;
  margin-top: .3rem; font-variant-numeric: tabular-nums; letter-spacing: -.02em; }
.kpi-hint { font-size: .78rem; color: var(--muted); margin-top: .28rem; line-height: 1.5; }
.kpi-card.accent .kpi-value { color: var(--brand); }
.kpi-card.danger .kpi-value { color: #C0453B; }
.kpi-card.ok .kpi-value { color: #0F7B5E; }

/* ---------------------------------------------------------------- 区块标题 */
.section-head { display: flex; align-items: baseline; gap: .6rem; margin: 1.7rem 0 .55rem;
  padding-bottom: .5rem; border-bottom: 1px solid var(--line); }
.section-head .bar { width: 3px; height: 16px; border-radius: 2px; background: var(--brand);
  transform: translateY(2px); }
.section-head h3 { margin: 0 !important; font-size: 1.02rem !important; font-weight: 640; }
.section-head .desc { color: var(--muted); font-size: .82rem; }

/* ---------------------------------------------------------------- 侧边栏 */
[data-testid="stSidebar"] {
  background: #FFFFFF; border-right: 1px solid var(--line);
}
[data-testid="stSidebar"] > div:first-child { padding-top: .2rem; }
[data-testid="stSidebar"] .block-container { padding: 1rem .9rem; }
.sb-brand { display: flex; align-items: center; gap: .65rem; padding: .35rem .2rem 1rem; }
.sb-logo { width: 34px; height: 34px; border-radius: 10px; flex: 0 0 34px;
  background: linear-gradient(140deg, #2563EB, #4F86F7); color: #fff;
  display: flex; align-items: center; justify-content: center; font-weight: 700; font-size: .95rem;
  box-shadow: 0 6px 14px -8px rgba(37, 99, 235, .8); }
.sb-title { font-size: .95rem; font-weight: 660; color: var(--ink); line-height: 1.3; }
.sb-meta { font-size: .74rem; color: var(--muted); margin-top: .1rem; }
.sb-label { font-size: .7rem; font-weight: 660; letter-spacing: .14em; color: #8A94A6;
  text-transform: uppercase; margin: .2rem 0 .45rem .25rem; }

/* 把 radio 变成侧边导航项 */
[data-testid="stSidebar"] [role="radiogroup"] { gap: .18rem; }
[data-testid="stSidebar"] [role="radiogroup"] > label {
  padding: .5rem .65rem; border-radius: 9px; cursor: pointer;
  transition: background .15s ease, color .15s ease;
  font-size: .9rem; font-weight: 520; color: #3D4A5C;
}
[data-testid="stSidebar"] [role="radiogroup"] > label:hover { background: #F1F5FB; color: var(--brand-dark); }
[data-testid="stSidebar"] [role="radiogroup"] > label > div:first-child { display: none; }
[data-testid="stSidebar"] [role="radiogroup"] > label:has(input:checked) {
  background: var(--brand-soft); color: var(--brand-dark); font-weight: 640;
  box-shadow: inset 2px 0 0 var(--brand);
}
[data-testid="stSidebar"] [role="radiogroup"] label p { font-size: .9rem !important; }

/* ---------------------------------------------------------------- 容器/卡片 */
[data-testid="stVerticalBlockBorderWrapper"] {
  background: var(--surface); border-radius: var(--radius);
}
div[data-testid="stVerticalBlockBorderWrapper"] > div {
  border-radius: var(--radius);
}
[data-testid="stForm"], [data-testid="stExpander"] details {
  border: 1px solid var(--line) !important; border-radius: var(--radius) !important;
  background: var(--surface); box-shadow: var(--shadow-sm);
}
[data-testid="stExpander"] summary { font-size: .88rem; font-weight: 560; color: #35414F; }
[data-testid="stExpander"] summary:hover { color: var(--brand); }

/* ---------------------------------------------------------------- 表格 */
[data-testid="stDataFrame"], [data-testid="stTable"] {
  border: 1px solid var(--line); border-radius: 12px; overflow: hidden;
  background: var(--surface); box-shadow: var(--shadow-sm);
}
[data-testid="stDataFrame"] [role="columnheader"] {
  background: #F7F9FC !important; font-weight: 620 !important; color: #334155 !important;
  letter-spacing: .01em;
}
[data-testid="stDataFrame"] [role="gridcell"] { font-variant-numeric: tabular-nums; }
[data-testid="stDataFrame"] [role="row"]:hover [role="gridcell"] { background: #F8FBFF; }

/* markdown 表格（业务建议里的动作矩阵等） */
[data-testid="stMarkdownContainer"] table {
  border-collapse: separate; border-spacing: 0; width: auto; min-width: 60%;
  border: 1px solid var(--line); border-radius: 12px; overflow: hidden;
  background: var(--surface); box-shadow: var(--shadow-sm); margin: .4rem 0 .8rem;
}
[data-testid="stMarkdownContainer"] thead th {
  background: #F7F9FC !important; color: #334155 !important; font-weight: 620 !important;
  font-size: .84rem; padding: .55rem .8rem !important; border-bottom: 1px solid var(--line);
  text-align: left;
}
[data-testid="stMarkdownContainer"] tbody td {
  font-size: .87rem; padding: .5rem .8rem !important; border-bottom: 1px solid #F0F3F9;
  color: #2C3646;
}
[data-testid="stMarkdownContainer"] tbody tr:last-child td { border-bottom: none; }
[data-testid="stMarkdownContainer"] tbody tr:hover td { background: #FAFCFF; }
[data-testid="stMarkdownContainer"] blockquote {
  border-left: 3px solid #CBD8EA; background: #FAFBFD; margin: .6rem 0;
  padding: .55rem .9rem; border-radius: 0 10px 10px 0; color: #4A5568;
}
[data-testid="stMarkdownContainer"] code {
  background: #F1F4F9; color: #B4432F; padding: .1rem .35rem; border-radius: 5px;
  font-size: .84em;
}

/* ---------------------------------------------------------------- 表单控件 */
[data-testid="stSelectbox"] div[data-baseweb="select"] > div,
[data-testid="stMultiSelect"] div[data-baseweb="select"] > div,
[data-testid="stTextInput"] input, [data-testid="stNumberInput"] input,
[data-testid="stDateInput"] input {
  border-radius: 9px !important; border-color: #DCE2EC !important;
  background: #FFFFFF !important; font-size: .89rem !important;
}
[data-testid="stSelectbox"] div[data-baseweb="select"] > div:hover,
[data-testid="stTextInput"] input:hover, [data-testid="stNumberInput"] input:hover {
  border-color: #B9C6DC !important;
}
[data-testid="stSelectbox"] div[data-baseweb="select"] > div:focus-within,
[data-testid="stTextInput"] input:focus, [data-testid="stNumberInput"] input:focus {
  border-color: var(--brand) !important;
  box-shadow: 0 0 0 3px rgba(37, 99, 235, .12) !important;
}
[data-testid="stWidgetLabel"] p, label p { font-size: .82rem !important; color: #4A5568 !important;
  font-weight: 550; }
[data-testid="stSlider"] [data-baseweb="slider"] div[role="slider"] { box-shadow: 0 1px 4px rgba(0,0,0,.18); }
[data-testid="stFileUploaderDropzone"] {
  border: 1px dashed #C9D4E5 !important; border-radius: 12px !important; background: #FBFCFE !important;
}
[data-testid="stFileUploaderDropzone"]:hover { border-color: var(--brand) !important; background: #F7FAFF !important; }

/* ---------------------------------------------------------------- 按钮 */
.stButton > button, [data-testid="stDownloadButton"] > button, [data-testid="stFormSubmitButton"] > button {
  border-radius: 9px; border: 1px solid var(--line); background: var(--surface); color: #2C3646;
  font-weight: 580; font-size: .875rem; padding: .42rem .95rem; box-shadow: var(--shadow-sm);
  transition: background .15s ease, border-color .15s ease, transform .12s ease, box-shadow .15s ease;
}
.stButton > button:hover, [data-testid="stDownloadButton"] > button:hover {
  border-color: #C7D3E6; background: #F8FAFD; transform: translateY(-1px);
  box-shadow: 0 4px 12px -6px rgba(16, 24, 40, .35);
}
.stButton > button[kind="primary"], [data-testid="stBaseButton-primary"] {
  background: var(--brand); border-color: var(--brand); color: #fff;
  box-shadow: 0 8px 18px -10px rgba(37, 99, 235, .9);
}
.stButton > button[kind="primary"]:hover {
  background: var(--brand-dark); border-color: var(--brand-dark); color: #fff;
}

/* ---------------------------------------------------------------- 提示/标签 */
[data-testid="stAlert"] { border-radius: 12px; border: 1px solid var(--line);
  box-shadow: var(--shadow-sm); font-size: .89rem; }
[data-testid="stAlert"] p { font-size: .89rem !important; margin: 0; }
[data-testid="stMetric"] { background: var(--surface); border: 1px solid var(--line);
  border-radius: 12px; padding: .8rem .95rem; box-shadow: var(--shadow-sm); }
[data-testid="stMetricLabel"] p { font-size: .78rem !important; color: var(--muted) !important; }
[data-testid="stMetricValue"] { font-size: 1.45rem; font-weight: 680; color: var(--ink); }

/* tabs */
[data-testid="stTabs"] [data-baseweb="tab-list"] {
  gap: .3rem; background: #EDF1F8; padding: .28rem; border-radius: 11px; border: none;
}
[data-testid="stTabs"] button[data-baseweb="tab"] {
  border-radius: 8px; padding: .35rem .95rem; font-size: .875rem; font-weight: 560; color: #55627A;
}
[data-testid="stTabs"] button[data-baseweb="tab"][aria-selected="true"] {
  background: #FFFFFF; color: var(--brand-dark); box-shadow: var(--shadow-sm);
}
[data-testid="stTabs"] [data-baseweb="tab-highlight"], [data-testid="stTabs"] [data-baseweb="tab-border"] {
  display: none;
}

/* 图片与图表容器 */
[data-testid="stImage"] img { border-radius: 12px; border: 1px solid var(--line);
  box-shadow: var(--shadow-sm); background: #fff; }
.js-plotly-plot .plotly .modebar { opacity: .25; }
[data-testid="stPlotlyChart"]:hover .modebar { opacity: 1; }

/* 空状态 */
.empty-state { text-align: center; padding: 2.2rem 1rem; border: 1px dashed #D6DEEC;
  border-radius: var(--radius); background: #FBFCFE; color: var(--muted); font-size: .88rem; }
.empty-state .icon { font-size: 1.5rem; display: block; margin-bottom: .4rem; }

/* 页脚 */
.app-footer { margin-top: 2.4rem; padding-top: 1rem; border-top: 1px solid var(--line);
  display: flex; justify-content: space-between; gap: 1rem; flex-wrap: wrap;
  color: #8A94A6; font-size: .78rem; }

/* 滚动条 */
::-webkit-scrollbar { width: 10px; height: 10px; }
::-webkit-scrollbar-thumb { background: #CFD8E6; border-radius: 8px; border: 2px solid var(--canvas); }
::-webkit-scrollbar-thumb:hover { background: #B7C3D6; }

/* ---------------------------------------------------------------- 响应式 */
@media (max-width: 1200px) {
  .block-container, [data-testid="stMainBlockContainer"] { padding: 1.3rem 1.4rem 2.6rem; }
}
@media (max-width: 900px) {
  .block-container, [data-testid="stMainBlockContainer"] { padding: 1rem .9rem 2.2rem; }
  .app-header { padding: 1rem 1.05rem; border-radius: 14px; }
  .app-header h1 { font-size: 1.35rem !important; }
  .kpi-value { font-size: 1.4rem; }
  .kpi-grid { grid-template-columns: repeat(2, minmax(0, 1fr)) !important; }
  h2 { font-size: 1.12rem !important; }
  /* 窄屏 markdown 表格改为横向滚动，不要压成竖排单字 */
  [data-testid="stMarkdownContainer"] { overflow-x: auto; }
  [data-testid="stMarkdownContainer"] table { min-width: 520px; }
  [data-testid="stMarkdownContainer"] th, [data-testid="stMarkdownContainer"] td {
    white-space: nowrap;
  }
}
@media (max-width: 560px) {
  .kpi-grid { grid-template-columns: 1fr !important; }
  .app-sub { font-size: .86rem; }
}
</style>
"""


# --------------------------------------------------------------------------- 组件
def inject_theme() -> None:
    """在 app.py 里调用一次，全局生效。"""
    st.markdown(GLOBAL_CSS, unsafe_allow_html=True)


def page_header(title: str, subtitle: str = "", eyebrow: str = "", chips: Sequence[str] = ()) -> None:
    """统一页头：小帽子标题 + 主标题 + 副标题 + 胶囊标签。"""
    parts = [f'<div class="app-header">']
    if eyebrow:
        parts.append(f'<div class="app-eyebrow">{eyebrow}</div>')
    parts.append(f"<h1>{title}</h1>")
    if subtitle:
        parts.append(f'<div class="app-sub">{subtitle}</div>')
    if chips:
        parts.append('<div class="app-chips">' + "".join(
            f'<span class="chip">{c}</span>' for c in chips) + "</div>")
    parts.append("</div>")
    st.markdown("".join(parts), unsafe_allow_html=True)


def section(title: str, desc: str = "") -> None:
    """区块标题：左侧色条 + 标题 + 灰色说明，比裸 h3 更像产品。"""
    extra = f'<span class="desc">{desc}</span>' if desc else ""
    st.markdown(
        f'<div class="section-head"><span class="bar"></span><h3>{title}</h3>{extra}</div>',
        unsafe_allow_html=True,
    )


def kpi_cards(items: Iterable[tuple], columns: int | None = None, tone: str = "") -> None:
    """KPI 卡片网格。items 元素为 (标签, 数值, 提示) 或 (标签, 数值, 提示, 色调)。

    tone 支持 accent / danger / ok，用于强调方向（越高越危险等）。
    """
    items = list(items)
    n = columns or min(len(items), 5) or 1
    cards = []
    for it in items:
        label, value = it[0], it[1]
        hint = it[2] if len(it) > 2 and it[2] else ""
        card_tone = it[3] if len(it) > 3 and it[3] else tone
        hint_html = f'<div class="kpi-hint">{hint}</div>' if hint else ""
        cards.append(
            f'<div class="kpi-card {card_tone}">'
            f'<div class="kpi-label">{label}</div>'
            f'<div class="kpi-value">{value}</div>{hint_html}</div>'
        )
    st.markdown(
        f'<div class="kpi-grid" style="grid-template-columns:repeat({n}, minmax(0, 1fr))">'
        + "".join(cards) + "</div>",
        unsafe_allow_html=True,
    )


def empty_state(text: str, icon: str = "◎") -> None:
    st.markdown(
        f'<div class="empty-state"><span class="icon">{icon}</span>{text}</div>',
        unsafe_allow_html=True,
    )


def sidebar_brand(title: str, meta: str, initials: str = "CH") -> None:
    st.sidebar.markdown(
        f'<div class="sb-brand"><div class="sb-logo">{initials}</div>'
        f'<div><div class="sb-title">{title}</div><div class="sb-meta">{meta}</div></div></div>',
        unsafe_allow_html=True,
    )


def sidebar_label(text: str) -> None:
    st.sidebar.markdown(f'<div class="sb-label">{text}</div>', unsafe_allow_html=True)


def footer(left: str, right: str = "") -> None:
    st.markdown(
        f'<div class="app-footer"><span>{left}</span><span>{right}</span></div>',
        unsafe_allow_html=True,
    )


def style_fig(fig: go.Figure, height: int = 360, legend: bool = True) -> go.Figure:
    """统一的图表外观：白底、细网格、克制的字体层级。"""
    fig.update_layout(
        height=height,
        margin=dict(l=8, r=8, t=52, b=8),
        font=dict(family='Inter, "Microsoft YaHei", sans-serif', size=12.5, color="#42506B"),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        title=dict(font=dict(size=14.5, color="#16202E"), x=0.01, xanchor="left", y=0.97),
        hoverlabel=dict(bgcolor="#FFFFFF", bordercolor="#E4E9F2",
                        font=dict(size=12, color="#16202E")),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0,
                    font=dict(size=11.5), bgcolor="rgba(0,0,0,0)"),
        showlegend=legend,
        colorway=[COLOR_STAY, COLOR_CHURN, COLOR_ACCENT, "#6B8E7B", "#8C7BA6", "#4F8FA6"],
    )
    axis = dict(linecolor="#E4E9F2", gridcolor="#EEF2F8", zeroline=False,
                tickfont=dict(size=11.5, color="#66738A"), title_font=dict(size=11.5, color="#66738A"))
    fig.update_xaxes(**axis)
    fig.update_yaxes(**axis)
    return fig
