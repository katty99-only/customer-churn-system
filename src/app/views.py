"""Streamlit 各页面视图。每个函数就是一个独立页面，由 app.py 路由。"""
from __future__ import annotations

import io

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from src.app.data import (
    FIG_DIR,
    load_customers,
    load_lift,
    load_meta,
    load_metrics,
    load_model,
    load_model_comparison,
    score_frame,
)
from src.data.load_data import BASE_DIR
from src.app import ui
from src.app.roi import gain_curve, scenario_table, simulate_budget

COLOR_CHURN = ui.COLOR_CHURN
COLOR_STAY = ui.COLOR_STAY
COLOR_ACCENT = ui.COLOR_ACCENT

# 中文标签映射，图表轴不用英文裸奔
LABELS = {
    "Contract": "合同类型",
    "InternetService": "网络服务",
    "PaymentMethod": "付款方式",
    "TechSupport": "技术支持",
    "OnlineSecurity": "在线安全",
    "PaperlessBilling": "电子账单",
    "SeniorCitizen_label": "是否老年",
    "TenureBucket": "在网时长",
    "MonthlyBucket": "月费档位",
    "ValueSegment": "价值分层",
    "RiskBand": "风险等级",
}


def _lbl(col: str) -> str:
    return LABELS.get(col, col)


# 数据里的取值是英文，展示层统一翻成中文（只影响显示，不改数据）
VALUE_CN = {
    "Month-to-month": "月付", "One year": "一年合约", "Two year": "两年合约",
    "DSL": "DSL 电话线", "Fiber optic": "光纤", "No": "无",
    "Electronic check": "电子支票", "Mailed check": "邮寄支票",
    "Bank transfer (automatic)": "银行代扣", "Credit card (automatic)": "信用卡代扣",
    "Yes": "有", "No internet service": "无网络服务", "No phone service": "无电话服务",
    "Female": "女", "Male": "男",
}


def _cn(series: pd.Series) -> pd.Series:
    """把英文取值翻成中文，未命中的保持原样。"""
    s = series.astype(str)
    return s.map(lambda v: VALUE_CN.get(v, v))


def _comma(df: pd.DataFrame, cols):
    """给展示用表加千分位。Streamlit 1.40 的 NumberColumn 只认 printf，
    没有分位符，只能借 pandas Styler 在显示层格式化，底层数值不变。"""
    fmt = {c: "{:,.0f}" for c in cols if c in df.columns}
    return df.style.format(fmt) if fmt else df


def _v(v):
    """单个取值的中文显示，供 selectbox 的 format_func 用。"""
    return VALUE_CN.get(str(v), str(v))


def _layout(fig: go.Figure, height: int = 380, legend: bool = True) -> go.Figure:
    """历史调用点保留这个函数名，实际样式统一走 ui.style_fig。"""
    return ui.style_fig(fig, height, legend)


def kpi_row(items: list, tone: str = "") -> None:
    """一行 KPI 卡片：接受 (标签, 数值, 提示[, 色调])。"""
    ui.kpi_cards(items, tone=tone)


# --------------------------------------------------------------------------- 1
def page_intro() -> None:
    ui.page_header(
        "客户流失分析及预测系统",
        "把一份原始客户清单做成可复现的分析链路：数据校验 → 清洗建模 → 入库 → SQL 分析 → 预测 → 交互交付。",
        eyebrow="Customer Churn · Portfolio",
        chips=["7,043 客户 · 21 字段", "ROC-AUC 0.843", "PR-AUC 0.660", "更新于 2026-12"],
    )

    # 结论里的比例全部现算，避免数据更新后文字与图表打架
    _df, _ = load_customers()
    _m2m = _df.loc[_df["Contract"] == "Month-to-month", "ChurnFlag"].mean()
    _two = _df.loc[_df["Contract"] == "Two year", "ChurnFlag"].mean()
    _early = _df.loc[_df["tenure"] <= 6, "ChurnFlag"].mean()
    _long = _df.loc[_df["tenure"] >= 24, "ChurnFlag"].mean()

    st.markdown(
        f"""
### 这个系统解决什么问题

电信行业获取一个新客户的成本是留住老客户的 5~7 倍。当你能提前识别"下个月可能走"的客户，
就可以把有限的挽留预算投在最值得救的人身上，而不是全量发券。

本系统把一份原始客户清单，做成一条**可复现的分析链路**：

| 环节 | 做法 | 产出 |
| --- | --- | --- |
| 数据接入 | 原始 CSV 校验 SHA-256，只读不改 | 指纹固定的数据底座 |
| 清洗建模表 | 类型修正、缺失判定、派生特征、双跑校验 | 7,043 × 30 分析宽表 |
| 入库 | MySQL 8.0 四表 + 外键约束 + 360 视图 | 可被 BI / 应用复用的数据源 |
| SQL 分析 | 24 条业务查询，覆盖结构、流失、价值 | 结论可回溯的查询结果集 |
| 探索分析 | 11 张图 + K-Means 分群 + Notebook | 流失画像与分群结构 |
| 预测建模 | 8 组配置交叉验证，按 PR-AUC 择优 | AUC 0.843 的可解释模型 |
| 交互系统 | Streamlit 7 个页面，单客 + 批量打分 | 本文这个应用 |
| 看板与报告 | Power BI 四页看板、PDF 报告 | 给管理层看的东西 |

### 三个核心结论

1. **流失是结构性的，不是偶发的**：月付合同流失率 {_m2m:.1%}，两年合约只有 {_two:.1%}，
   相差 {_m2m / max(_two, 1e-9):.0f} 倍。
2. **早期是最危险的窗口**：在网 6 个月内的客户流失率 {_early:.1%}，熬过两年降到 {_long:.1%}。
3. **高风险人群高度集中**：模型打分最高的 10% 客户里 77.3% 真的流失了，
   只打这一批人就能覆盖近三成的流失客户，效率是随机触达的 2.9 倍。
        """
    )

    df, source = load_customers()
    st.info(f"当前数据来源：**{source}**　｜　{len(df):,} 位客户　｜　流失率 {df['ChurnFlag'].mean():.2%}")

    ui.section("项目结构", "从原始文件到交付物的五段链路")
    c1, c2, c3 = st.columns(3)
    blocks = [
        ("① 数据底座", "原始 CSV 校验 SHA-256 后只读使用；清洗产出 7,043 × 30 宽表，两次运行指纹一致。"),
        ("② 数仓与 SQL", "MySQL 8.0 四表 + 外键 + 360 视图；24 条业务 SQL 覆盖结构、流失、价值三条线。"),
        ("③ 洞察与建模", "11 张 EDA 图 + K-Means 分群；8 组配置交叉验证择优，测试集只评估一次。"),
    ]
    for col, (title, text) in zip((c1, c2, c3), blocks):
        with col:
            st.markdown(
                f'<div class="kpi-card" style="min-height:132px">'
                f'<div class="kpi-label">{title}</div>'
                f'<div class="kpi-hint" style="margin-top:.5rem;font-size:.86rem;line-height:1.7;color:#3D4A5C">'
                f'{text}</div></div>',
                unsafe_allow_html=True,
            )
    st.caption("交付物：Streamlit 应用（本页）· Power BI 四页看板 · PDF 分析报告 · 自动化测试 60 条")


# --------------------------------------------------------------------------- 2
def page_overview() -> None:
    ui.page_header(
        "数据概览",
        "先看盘子有多大、钱在哪、人怎么分布。这一页所有口径都来自同一张清洗宽表，可与 SQL 结果逐项对账。",
        eyebrow="Overview",
        chips=["7,043 客户", "21 个原始字段 + 9 个派生字段"],
    )
    df, source = load_customers()

    kpi_row([
        ("客户总数", f"{len(df):,}", "样本内去重的独立客户"),
        ("整体流失率", f"{df['ChurnFlag'].mean():.2%}", f"已流失 {int(df['ChurnFlag'].sum()):,} 人", "danger"),
        ("月度收入池", f"{df['MonthlyCharges'].sum():,.0f}", "全部在网客户月费合计"),
        ("平均在网时长", f"{df['tenure'].mean():.1f} 月", f"中位数 {df['tenure'].median():.0f} 月"),
        ("人均累计贡献", f"{df['TotalCharges'].mean():,.0f}", "历史累计费用均值"),
    ])
    st.caption(f"数据来源：{source}")

    ui.section("客户结构", "柱长是人数，颜色深浅是该客群流失率，尾部直接标出比例")
    c1, c2, c3 = st.columns(3)
    for col, holder in [("Contract", c1), ("InternetService", c2), ("PaymentMethod", c3)]:
        g = (df.groupby(col, observed=True)
               .agg(客户数=("customerID", "size"), 流失率=("ChurnFlag", "mean"))
               .reset_index().sort_values("客户数"))
        norm = ((g["流失率"] - g["流失率"].min()) /
                max(float(g["流失率"].max() - g["流失率"].min()), 1e-9)).tolist()
        colors = px.colors.sample_colorscale([[0, "#3F6E9E"], [1, "#D9584C"]], norm)
        names = _cn(g[col])
        fig = go.Figure(go.Bar(
            y=names, x=g["客户数"], orientation="h",
            marker=dict(color=colors, line=dict(width=0)),
            text=[f"{c:,} 人 · {r:.1%}" for c, r in zip(g["客户数"], g["流失率"])],
            textposition="outside", cliponaxis=False, textfont=dict(size=11),
            customdata=names,
            hovertemplate="%{customdata}<br>客户数 %{x:,}<extra></extra>",
        ))
        fig.update_layout(title=_lbl(col), bargap=0.42,
                          yaxis=dict(automargin=True),
                          xaxis=dict(title="客户数", range=[0, g["客户数"].max() * 1.75]))
        _layout(fig, 300, legend=False)
        # 付款方式这类标签较长，交给 automargin 撑开左边距，别自己写死 l
        fig.update_layout(margin=dict(r=8, t=44, b=40))
        holder.plotly_chart(fig, use_container_width=True)

    ui.section("在网时长与月费分布", "留存与流失叠在同一坐标，看分布差异")
    c1, c2 = st.columns(2)
    status = df["ChurnFlag"].map({0: "留存", 1: "流失"})
    with c1:
        fig = px.histogram(df, x="tenure", color=status, nbins=36, barmode="overlay", opacity=0.85,
                           color_discrete_map={"留存": COLOR_STAY, "流失": COLOR_CHURN})
        fig.update_layout(title="在网时长分布", xaxis_title="在网时长（月）", yaxis_title="客户数",
                          legend_title_text="状态")
        _layout(fig, 340)
        c1.plotly_chart(fig, use_container_width=True)
    with c2:
        fig = px.histogram(df, x="MonthlyCharges", color=status, nbins=40, barmode="overlay", opacity=0.85,
                           color_discrete_map={"留存": COLOR_STAY, "流失": COLOR_CHURN})
        fig.update_layout(title="月费分布", xaxis_title="月费", yaxis_title="客户数", legend_title_text="状态")
        _layout(fig, 340)
        c2.plotly_chart(fig, use_container_width=True)

    with st.expander("查看数据表（前 200 行）"):
        st.dataframe(df.head(200), use_container_width=True, height=320)


# --------------------------------------------------------------------------- 3
def page_churn_analysis() -> None:
    ui.page_header(
        "流失分析",
        "先选维度，再看该维度下各客群的流失率与规模。柱状图全部附整体基线，避免把小样本的极端值当结论。",
        eyebrow="Diagnosis",
        chips=["10 个可切维度", "整体基线 26.5%"],
    )
    df, _ = load_customers()

    dim = st.selectbox(
        "分析维度",
        ["Contract", "InternetService", "PaymentMethod", "TechSupport", "OnlineSecurity",
         "TenureBucket", "MonthlyBucket", "ValueSegment", "SeniorCitizen_label", "PaperlessBilling"],
        format_func=_lbl,
    )
    order = df.groupby(dim, observed=True)["ChurnFlag"].mean().sort_values().index.tolist()
    g = (df.groupby(dim, observed=True)
           .agg(客户数=("customerID", "size"), 流失人数=("ChurnFlag", "sum"),
                流失率=("ChurnFlag", "mean"), 月费池=("MonthlyCharges", "sum"))
           .reindex(order).reset_index())

    c1, c2 = st.columns([3, 2])
    labels = _cn(g[dim])
    with c1:
        fig = go.Figure(go.Bar(
            x=labels, y=g["流失率"], marker_color=COLOR_CHURN,
            text=[f"{v:.1%}" for v in g["流失率"]], textposition="outside", cliponaxis=False,
            customdata=g[["客户数", "流失人数"]].to_numpy(),
            hovertemplate="%{x}<br>流失率 %{y:.1%}<br>客户数 %{customdata[0]:,}<br>"
                          "流失 %{customdata[1]:,}<extra></extra>",
        ))
        fig.add_hline(y=df["ChurnFlag"].mean(), line_dash="dash", line_color="#9AA5B5",
                      annotation_text=f"整体 {df['ChurnFlag'].mean():.1%}", annotation_position="top left")
        fig.update_layout(title=f"各{_lbl(dim)}流失率对比", yaxis_tickformat=".0%",
                          yaxis=dict(range=[0, max(g["流失率"].max() * 1.25, 0.1)]),
                          yaxis_title="流失率", xaxis_title=_lbl(dim), bargap=0.55)
        _layout(fig, 420, legend=False)
        st.plotly_chart(fig, use_container_width=True)
    with c2:
        fig = px.pie(g, names=labels, values="客户数", hole=0.58,
                     color_discrete_sequence=[COLOR_STAY, COLOR_CHURN, COLOR_ACCENT,
                                              "#5B8C5A", "#7D6B91", "#3E7C8C"])
        fig.update_traces(textinfo="label+percent", textfont_size=11,
                          marker=dict(line=dict(color="#FFFFFF", width=2)))
        fig.update_layout(title=f"{_lbl(dim)}客户规模占比")
        _layout(fig, 420, legend=False)
        c2.plotly_chart(fig, use_container_width=True)

    dim_table = g.rename(columns={dim: _lbl(dim)})
    dim_table[_lbl(dim)] = labels
    dim_table["流失率"] = (dim_table["流失率"] * 100).round(2)
    st.dataframe(
        _comma(dim_table, ["客户数", "流失人数", "月费池"]), use_container_width=True,
        hide_index=True,
        column_config={
            _lbl(dim): st.column_config.TextColumn(_lbl(dim), width="medium"),
            "客户数": st.column_config.NumberColumn("客户数"),
            "流失人数": st.column_config.NumberColumn("流失人数"),
            "流失率": st.column_config.ProgressColumn(
                "流失率", min_value=0.0, max_value=100.0, format="%.2f%%"),
            "月费池": st.column_config.NumberColumn("月费池（元）"),
        },
    )

    ui.section("交叉分析：合同类型 × 网络服务", "颜色越深流失越高，悬停看样本量")
    pivot_rate = df.pivot_table(index="Contract", columns="InternetService",
                                values="ChurnFlag", aggfunc="mean")
    pivot_cnt = df.pivot_table(index="Contract", columns="InternetService",
                               values="ChurnFlag", aggfunc="size")
    fig = px.imshow(pivot_rate, text_auto=".1%", color_continuous_scale="Reds", aspect="auto",
                    labels=dict(color="流失率"))
    fig.update_traces(customdata=pivot_cnt.values,
                      hovertemplate="合同 %{y}<br>网络 %{x}<br>流失率 %{z:.2%}<br>客户数 %{customdata}<extra></extra>")
    fig.update_layout(title="流失率热力（悬停看样本量）",
                      yaxis=dict(tickmode="array",
                                 tickvals=list(range(len(pivot_rate.index))),
                                 ticktext=[VALUE_CN.get(v, v) for v in pivot_rate.index.astype(str)]),
                      xaxis=dict(tickmode="array",
                                 tickvals=list(range(len(pivot_rate.columns))),
                                 ticktext=[VALUE_CN.get(v, v) for v in pivot_rate.columns.astype(str)]))
    _layout(fig, 380)
    st.plotly_chart(fig, use_container_width=True)

    ui.section("自定义筛选下钻", "组合条件看客群规模与收入敞口")
    f1, f2, f3 = st.columns(3)
    contracts = f1.multiselect("合同类型", sorted(df["Contract"].unique()),
                               default=list(df["Contract"].unique()))
    nets = f2.multiselect("网络服务", sorted(df["InternetService"].unique()),
                          default=list(df["InternetService"].unique()))
    tenure_range = f3.slider("在网时长（月）", 0, 72, (0, 72))
    sub = df[df["Contract"].isin(contracts) & df["InternetService"].isin(nets)
             & df["tenure"].between(*tenure_range)]
    if len(sub):
        kpi_row([
            ("筛选后客户", f"{len(sub):,}", None),
            ("流失率", f"{sub['ChurnFlag'].mean():.2%}", None),
            ("流失客户月费池", f"{sub.loc[sub['ChurnFlag'] == 1, 'MonthlyCharges'].sum():,.0f}", None),
        ])
    else:
        ui.empty_state("当前筛选条件下没有客户，试着放宽合同类型、网络服务或在网时长区间。", "🔍")


# --------------------------------------------------------------------------- 4
def page_segments() -> None:
    ui.page_header(
        "客户分群",
        "按价值（历史累计贡献）× 生命周期两层切分，回答「最该守的是谁」。",
        eyebrow="Segmentation",
        chips=["价值 M × 生命周期 L", "三条价值分层", "K-Means 交叉验证"],
    )
    df, _ = load_customers()

    st.markdown(
        """
> 说明：数据里没有最近一次消费时间和消费频次字段，所以这里不是标准 RFM，
> 只做「价值 M × 生命周期 L」二维分层，命名上不冒充 RFM。分层标签 A/B/C 中 A 为最高价值。
        """
    )
    seg = (df.groupby("ValueSegment", observed=True)
             .agg(客户数=("customerID", "size"), 流失率=("ChurnFlag", "mean"),
                  月费合计=("MonthlyCharges", "sum"), 人均累计=("TotalCharges", "mean"))
             .reset_index())
    seg["客户占比"] = seg["客户数"] / len(df)
    seg["收入占比"] = seg["月费合计"] / seg["月费合计"].sum()

    # 最高价值层按人均累计贡献认定，不能靠标签字面猜（标签是 A/B/C）
    high = seg.loc[seg["人均累计"].idxmax()]
    kpi_row([
        ("分层数", f"{len(seg)}", "按累计消费切三层"),
        ("最高价值层客户", f"{int(high['客户数']):,}", f"占客户 {high['客户占比']:.1%}"),
        ("最高价值层收入占比", f"{high['收入占比']:.1%}", "月费口径，不是累计消费口径"),
        ("最高价值层流失率", f"{high['流失率']:.1%}", "流失一个的损失最大", "danger"),
    ])

    c1, c2 = st.columns(2)
    with c1:
        fig = go.Figure()
        fig.add_trace(go.Bar(x=seg["ValueSegment"], y=seg["客户数"], name="客户数",
                             marker_color=COLOR_STAY,
                             text=[f"{v:,} 人" for v in seg["客户数"]],
                             textposition="inside", insidetextanchor="start",
                             textfont=dict(color="#FFFFFF", size=11), cliponaxis=False))
        fig.add_trace(go.Scatter(x=seg["ValueSegment"], y=seg["流失率"], name="流失率", yaxis="y2",
                                 mode="lines+markers+text", marker=dict(size=10, color=COLOR_CHURN),
                                 line=dict(color=COLOR_CHURN, width=2),
                                 text=[f"{v:.1%}" for v in seg["流失率"]],
                                 textposition="top center", textfont=dict(color=COLOR_CHURN),
                                 cliponaxis=False))
        fig.update_layout(title="价值分层：规模 vs 流失率",
                          yaxis=dict(title="客户数", rangemode="tozero"),
                          yaxis2=dict(title="流失率", overlaying="y", side="right",
                                      tickformat=".0%", showgrid=False,
                                      range=[0, float(seg["流失率"].max()) * 1.45]))
        _layout(fig, 380)
        c1.plotly_chart(fig, use_container_width=True)
    with c2:
        fig = px.bar(seg, x="ValueSegment", y="收入占比",
                     text=seg["收入占比"].map(lambda v: f"{v:.1%}"), color="ValueSegment",
                     color_discrete_sequence=[COLOR_STAY, COLOR_ACCENT, COLOR_CHURN])
        fig.update_traces(textposition="outside", cliponaxis=False)
        fig.update_layout(title="各层收入贡献占比（月费口径）", yaxis_tickformat=".0%",
                          yaxis_title="月费占比", xaxis_title="价值分层")
        _layout(fig, 380, legend=False)
        c2.plotly_chart(fig, use_container_width=True)

    seg_table = seg.rename(columns={"ValueSegment": "价值分层"})
    for _c in ["流失率", "客户占比", "收入占比"]:
        seg_table[_c] = seg_table[_c] * 100
    st.dataframe(
        _comma(seg_table, ["客户数", "月费合计", "人均累计"]), use_container_width=True,
        hide_index=True,
        column_config={
            "客户数": st.column_config.NumberColumn("客户数"),
            "流失率": st.column_config.NumberColumn("流失率", format="%.1f%%"),
            "月费合计": st.column_config.NumberColumn("月费合计（元）"),
            "人均累计": st.column_config.NumberColumn("人均累计（元）"),
            "客户占比": st.column_config.NumberColumn("客户占比", format="%.1f%%"),
            "收入占比": st.column_config.NumberColumn("收入占比（月费）", format="%.1f%%"),
        },
    )

    ui.section("生命周期 × 价值 矩阵", "格子颜色为流失率，悬停看该格客户数")
    # observed=False 显式写出：两张表都是分类列交叉，需要保留空组合；
    # pandas 2.2 起不写会发 FutureWarning（默认值将来会变成 True）
    grid = df.pivot_table(index="TenureBucket", columns="ValueSegment",
                          values="ChurnFlag", aggfunc="mean", observed=False)
    cnt = df.pivot_table(index="TenureBucket", columns="ValueSegment",
                         values="ChurnFlag", aggfunc="size", observed=False)
    fig = px.imshow(grid, text_auto=".0%", color_continuous_scale="Reds", aspect="auto",
                    labels=dict(x="价值分层", y="在网时长区间", color="流失率"))
    fig.update_traces(customdata=cnt.values,
                      hovertemplate="在网 %{y}<br>价值 %{x}<br>流失率 %{z:.2%}<br>客户数 %{customdata}<extra></extra>")
    _layout(fig, 420)
    st.plotly_chart(fig, use_container_width=True)

    st.markdown(
        """
**读法**：左上角（新客户 + 低价值）流失率最高但单个客户价值低，
右下角（老客户 + 高价值）流失率低、但一旦流失损失最大。
运营资源应优先压在第 3 象限——**老客户中的高价值人群**，他们的流失是真正的收入缺口。
        """
    )


# --------------------------------------------------------------------------- 5
def page_predict() -> None:
    ui.page_header(
        "流失预测",
        "单客打分看「这个人会不会走」，批量打分看「今天该打给谁」。两处都用同一个模型与同一个判定阈值。",
        eyebrow="Prediction",
        chips=["GradientBoosting", "阈值 0.369", "测试集 PR-AUC 0.660"],
    )
    model, meta = load_model(), load_meta()
    thr = meta["threshold"]

    tab1, tab2 = st.tabs(["单个客户打分", "批量打分"])

    with tab1:
        c1, c2, c3 = st.columns(3)
        with c1:
            tenure = st.slider("在网时长（月）", 0, 72, 2)
            contract = st.selectbox("合同类型", ["Month-to-month", "One year", "Two year"],
                                    format_func=_v)
            internet = st.selectbox("网络服务", ["Fiber optic", "DSL", "No"], format_func=_v)
            monthly = st.slider("月费", 18.0, 120.0, 95.0, 0.25)
        with c2:
            payment = st.selectbox("付款方式", ["Electronic check", "Mailed check",
                                              "Bank transfer (automatic)",
                                              "Credit card (automatic)"], format_func=_v)
            tech = st.selectbox("技术支持", ["No", "Yes", "No internet service"], format_func=_v)
            security = st.selectbox("在线安全", ["No", "Yes", "No internet service"], format_func=_v)
            paperless = st.selectbox("电子账单", ["Yes", "No"], format_func=_v)
        with c3:
            gender = st.selectbox("性别", ["Female", "Male"], format_func=_v)
            senior = st.selectbox("是否老年", [0, 1], format_func=lambda v: "是" if v else "否")
            partner = st.selectbox("是否有伴侣", ["No", "Yes"], format_func=_v)
            dependents = st.selectbox("是否有家属", ["No", "Yes"], format_func=_v)

        with st.expander("更多字段（影响较小，可用默认值）"):
            d1, d2, d3 = st.columns(3)
            phone = d1.selectbox("电话服务", ["Yes", "No"], format_func=_v)
            multi = d2.selectbox("多线路", ["No", "Yes", "No phone service"], format_func=_v)
            backup = d3.selectbox("在线备份", ["No", "Yes", "No internet service"], format_func=_v)
            d4, d5, d6 = st.columns(3)
            protect = d4.selectbox("设备保护", ["No", "Yes", "No internet service"], format_func=_v)
            tv = d5.selectbox("流媒体电视", ["No", "Yes", "No internet service"], format_func=_v)
            movies = d6.selectbox("流媒体电影", ["No", "Yes", "No internet service"], format_func=_v)

        services = [phone == "Yes", multi == "Yes", backup == "Yes", protect == "Yes",
                    tech == "Yes", security == "Yes", tv == "Yes", movies == "Yes"]
        row = {
            "gender": gender, "SeniorCitizen": senior, "Partner": partner, "Dependents": dependents,
            "tenure": tenure, "PhoneService": phone, "MultipleLines": multi,
            "InternetService": internet, "OnlineSecurity": security, "OnlineBackup": backup,
            "DeviceProtection": protect, "TechSupport": tech, "StreamingTV": tv,
            "StreamingMovies": movies, "Contract": contract, "PaperlessBilling": paperless,
            "PaymentMethod": payment, "MonthlyCharges": monthly,
            "TotalCharges": round(monthly * max(tenure, 1), 2),
            "ServiceCount": int(sum(services)), "HasInternet": int(internet != "No"),
        }
        X = pd.DataFrame([row])[meta["features"]]
        p = float(model.predict_proba(X)[:, 1][0])

        band = "高风险" if p >= 0.6 else ("中风险" if p >= thr else "低风险")
        color = {"高风险": COLOR_CHURN, "中风险": COLOR_ACCENT, "低风险": COLOR_STAY}[band]

        c1, c2 = st.columns([1, 1.4])
        with c1:
            fig = go.Figure(go.Indicator(
                mode="gauge+number", value=p * 100,
                number={"suffix": "%", "font": {"size": 40}},
                title={"text": f"流失概率 · {band}"},
                gauge={
                    "axis": {"range": [0, 100], "ticksuffix": "%"},
                    "bar": {"color": color},
                    "steps": [
                        {"range": [0, thr * 100], "color": "#EAF0F6"},
                        {"range": [thr * 100, 60], "color": "#FBEFD9"},
                        {"range": [60, 100], "color": "#F7DEDE"},
                    ],
                    "threshold": {"line": {"color": "#333333", "width": 2},
                                  "thickness": 0.8, "value": thr * 100},
                },
            ))
            fig.update_layout(height=300, margin=dict(l=20, r=20, t=50, b=10),
                              paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                              font=dict(family='Inter, "Microsoft YaHei", sans-serif',
                                        size=12, color="#42506B"))
            st.plotly_chart(fig, use_container_width=True)
            st.caption(f"判定阈值 {thr:.2f}（训练集 OOF 上 F1 最优点），阈值线已在仪表盘标出。")

        with c2:
            ui.kpi_cards([
                ("流失概率", f"{p:.1%}", f"阈值 {thr:.2f}",
                 "danger" if band == "高风险" else ("accent" if band == "中风险" else "ok")),
                ("风险等级", band, "≥60% 高风险 / ≥阈值 中风险"),
                ("预估年化价值", f"{monthly * 12:,.0f}", "该客户一年带来的收入，即挽回预算上限"),
            ], columns=3)
            st.markdown(f"**结论：该客户属于「{band}」**，建议动作如下——")
            if band == "高风险":
                st.error(
                    "① 24 小时内电话外呼，主管跟进；② 优先推荐折扣换两年合约；"
                    "③ 送 3 个月技术支持；④ 若为光纤用户，同步排查网络质量投诉。"
                )
            elif band == "中风险":
                st.warning("① 纳入本周触达名单，短信 + 优惠券；② 引导签约一年合约；③ 观察账单异常与投诉记录。")
            else:
                st.success("① 常规维护即可；② 可做升级销售（叠加流媒体或提速）。")

        ui.section("为什么会流失（SHAP 局部解释）", "按原始特征聚合，只显示影响最大的 8 项")
        st.caption("红色向右＝推高流失概率；蓝色向左＝拉低流失概率。数值单位是对数几率，可相加。")
        try:
            from src.app import explain as explain_mod

            detail = explain_mod.local_table(model, X, raw=pd.DataFrame([row]), top_k=8)
            detail = detail.sort_values("SHAP")
            fig = go.Figure(go.Bar(
                x=detail["SHAP"], y=detail["特征"], orientation="h",
                marker_color=[COLOR_CHURN if v > 0 else COLOR_STAY for v in detail["SHAP"]],
                text=[f"{v:+.2f}" for v in detail["SHAP"]], textposition="outside",
            ))
            fig.update_layout(title="该客户的流失驱动因素（相对典型客户）",
                              xaxis_title="SHAP（对数几率）", yaxis_title="", showlegend=False)
            _layout(fig, 380)
            st.plotly_chart(fig, use_container_width=True)
            st.caption(f"一句话解释：{explain_mod.top_reasons_text(detail.sort_values('SHAP', key=abs, ascending=False), 3)}")
        except Exception as exc:  # noqa: BLE001
            st.warning(f"SHAP 解释不可用：{exc}")

    with tab2:
        st.markdown(
            "上传与 `data/raw/Telco-Customer-Churn.csv` **同结构**的原始客户表（21 列），"
            "系统会自动清洗后打分。"
        )
        up = st.file_uploader("选择 CSV 文件", type=["csv"])
        if st.button("用示例数据演示（前 300 行）", type="primary"):
            from src.data.data_cleaning import clean

            raw = pd.read_csv(BASE_DIR / "data" / "raw" / "Telco-Customer-Churn.csv", nrows=300)
            _render_batch(_scored_with_reasons(clean(raw)[0]))
        if up is not None:
            try:
                from src.data.data_cleaning import clean

                _render_batch(_scored_with_reasons(clean(pd.read_csv(up))[0]))
            except Exception as exc:  # noqa: BLE001
                st.error(f"处理失败：{exc}")


def _scored_with_reasons(df: pd.DataFrame) -> pd.DataFrame:
    """打分 + 主因列。SHAP 失败时退回不带主因的结果，不让整页崩。"""
    from src.app import explain as explain_mod

    scored = score_frame(df)
    try:
        return explain_mod.add_reasons(load_model(), df, scored, k=3)
    except Exception as exc:  # noqa: BLE001
        st.warning(f"主因列生成失败（其余结果照常可用）：{exc}")
        return scored


def _render_batch(scored: pd.DataFrame) -> None:
    n = len(scored)
    hi = int((scored["RiskBand"] == "高风险").sum())
    kpi_row([
        ("客户数", f"{n:,}", None),
        ("高风险", f"{hi:,}（{hi / n:.1%}）", "概率 ≥ 60%"),
        ("平均流失概率", f"{scored['ChurnProbability'].mean():.2%}", None),
    ])
    fig = px.histogram(scored, x="ChurnProbability", nbins=30, color_discrete_sequence=[COLOR_STAY])
    fig.update_layout(title="流失概率分布", xaxis_title="预测流失概率", yaxis_title="客户数")
    _layout(fig, 320)
    st.plotly_chart(fig, use_container_width=True)

    show = scored.sort_values("ChurnProbability", ascending=False)
    cols = [c for c in ["customerID", "tenure", "Contract", "InternetService", "MonthlyCharges",
                        "ChurnProbability", "RiskBand", "主因"] if c in show.columns]
    st.dataframe(show[cols].head(100), use_container_width=True, height=320, hide_index=True)
    c1, c2 = st.columns(2)
    with c1:
        st.download_button("下载打分结果 CSV", show[cols].to_csv(index=False).encode("utf-8-sig"),
                           file_name="churn_scored.csv", mime="text/csv")
    with c2:
        from src.app.exports import build_workbook

        st.download_button(
            "下载完整名单工作簿（Excel）",
            build_workbook(scored, load_meta()),
            file_name="客户流失风险名单.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )


# --------------------------------------------------------------------------- 6
def page_evaluate() -> None:
    ui.page_header(
        "模型评估",
        f"最优模型 {load_meta()['model_name']}：8 组配置各做 5 折交叉验证，按 PR-AUC 择优；测试集只评估一次，避免反复调参把指标调漂亮。",
        eyebrow="Evaluation",
        chips=["5 折交叉验证", "测试集只评一次", "SHAP 可解释"],
    )
    metrics, meta = load_metrics(), load_meta()

    kpi_row([
        ("ROC-AUC", f"{metrics['roc_auc']:.4f}", "排序能力"),
        ("PR-AUC", f"{metrics['pr_auc']:.4f}", f"随机基线仅 {metrics['churn_rate']:.3f}"),
        ("精确率", f"{metrics['precision']:.4f}", "触达名单的命中率"),
        ("召回率", f"{metrics['recall']:.4f}", "流失客户被提前捞出的比例"),
        ("F1", f"{metrics['f1']:.4f}", "阈值 0.369 下的综合表现"),
    ])
    st.caption(
        f"测试集 {metrics['n_test']:,} 人只评估一次；判定阈值 {meta['threshold']:.3f} 在训练集 OOF 上确定。"
    )

    st.image(str(FIG_DIR / "13_roc_pr_curves.png"), caption="ROC 与 PR 曲线",
             use_container_width=True)

    c1, c2 = st.columns([1, 1])
    c1.image(str(FIG_DIR / "12_confusion_matrix.png"), caption="混淆矩阵（阈值 0.37）",
             use_container_width=True)
    c2.image(str(FIG_DIR / "14_threshold_tradeoff.png"), caption="阈值—指标权衡与概率校准",
             use_container_width=True)

    ui.section("模型对比（5 折交叉验证）", "按 CV PR-AUC 排序，SMOTE 版本并未带来收益")
    comp = load_model_comparison()
    st.dataframe(
        comp, use_container_width=True, hide_index=True,
        column_config={
            "CV_ROC_AUC": st.column_config.NumberColumn("CV ROC-AUC", format="%.4f"),
            "CV_PR_AUC": st.column_config.NumberColumn("CV PR-AUC", format="%.4f"),
            "CV_F1(最优阈值)": st.column_config.NumberColumn("CV F1（最优阈值）", format="%.4f"),
            "阈值": st.column_config.NumberColumn("阈值", format="%.3f"),
            "训练耗时(s)": st.column_config.NumberColumn("训练耗时（秒）", format="%.1f"),
        },
    )

    st.image(str(FIG_DIR / "15_shap_summary.png"), caption="SHAP 全局特征影响（推高流失的因素在右）",
             use_container_width=True)

    ui.section("十分位提升", "按概率排序切十档，看每档的捕获效率")
    lift = load_lift().copy()
    lift["流失率"] = lift["流失率"] * 100
    lift["累计捕获率"] = lift["累计捕获率"] * 100
    st.dataframe(
        _comma(lift, ["流失客户月费池"]), use_container_width=True, hide_index=True,
        column_config={
            "人数": st.column_config.NumberColumn("人数", format="%d"),
            "流失人数": st.column_config.NumberColumn("流失人数", format="%d"),
            "流失率": st.column_config.ProgressColumn(
                "流失率", min_value=0.0, max_value=100.0, format="%.1f%%"),
            "流失客户月费池": st.column_config.NumberColumn("流失客户月费池（元）"),
            "提升倍数": st.column_config.NumberColumn("提升倍数", format="%.2fx"),
            "累计捕获率": st.column_config.NumberColumn("累计捕获率", format="%.1f%%"),
        },
    )
    st.markdown(
        f"""
- 最高风险十分位（D1）流失率 **{lift['流失率'].iloc[0]:.2%}**，是最低十分位（D10）的
  **{lift['流失率'].iloc[0] / max(lift['流失率'].iloc[-1], 1e-9):.0f} 倍**；
- 只打前 4 个十分位（40% 客户）就能覆盖 **{lift['累计捕获率'].iloc[3]:.1%}** 的流失客户。
        """
    )

    st.image(str(FIG_DIR / "16_feature_importance.png"), caption="全局特征重要性 TOP15",
             use_container_width=True)


# --------------------------------------------------------------------------- 7
def page_advice() -> None:
    ui.page_header(
        "业务建议",
        "这一页回答三件事：钱在哪里流失、按风险该怎么打、预算该打多少人。结论都能落到名单和金额上。",
        eyebrow="Action",
        chips=["三档动作", "预算测算", "名单可直接导出"],
    )
    df, _ = load_customers()
    metrics, meta = load_metrics(), load_meta()
    scored = score_frame(df)
    churn_mrr = scored.loc[scored["ChurnFlag"] == 1, "MonthlyCharges"].sum()

    st.markdown(
        f"""
当前客户池月费合计 **{df['MonthlyCharges'].sum():,.0f}**，其中已流失客户的月费是 **{churn_mrr:,.0f}**，
年化约 **{churn_mrr * 12 / 10000:.1f} 万**。这不是抽象比例，是可以直接对账的收入缺口。
        """
    )

    ui.section("一、按风险分层分配动作", "模型把客户分成三档，动作与预算按档位差异化")
    band = (scored.groupby("RiskBand", observed=True)
              .agg(客户数=("customerID", "size"), 实际流失率=("ChurnFlag", "mean"),
                   月费合计=("MonthlyCharges", "sum")).reset_index())
    band["客户占比"] = band["客户数"] / len(scored)
    band_disp = band.rename(columns={"RiskBand": "风险档"}).sort_values(
        "实际流失率", ascending=False).copy()
    band_disp["实际流失率"] = band_disp["实际流失率"] * 100
    band_disp["客户占比"] = band_disp["客户占比"] * 100
    st.dataframe(
        _comma(band_disp, ["客户数", "月费合计"]), use_container_width=True, hide_index=True,
        column_config={
            "客户数": st.column_config.NumberColumn("客户数"),
            "实际流失率": st.column_config.ProgressColumn(
                "实际流失率", min_value=0.0, max_value=100.0, format="%.1f%%"),
            "月费合计": st.column_config.NumberColumn("月费合计（元）"),
            "客户占比": st.column_config.NumberColumn("客户占比", format="%.1f%%"),
        },
    )
    st.markdown(
        """
| 档位 | 判定 | 建议动作 | 预算分配 |
| --- | --- | --- | --- |
| 高风险 | 概率 ≥ 60% | 24 小时内电话外呼 + 主管二次跟进 + 折扣换约 | 60% |
| 中风险 | 阈值 ~ 60% | 短信/推送 + 优惠券 + 引导签年度合约 | 30% |
| 低风险 | < 阈值 | 只做常规维护与升级销售，不打扰 | 10% |
        """
    )

    # 这三条结论的数字全部现算，避免写死后与数据或口径漂移
    m2m_rate = df.loc[df["Contract"] == "Month-to-month", "ChurnFlag"].mean()
    two_year_rate = df.loc[df["Contract"] == "Two year", "ChurnFlag"].mean()
    early_rate = df.loc[df["tenure"] <= 6, "ChurnFlag"].mean()
    combo = df[(df["InternetService"] == "Fiber optic")
               & (df["PaymentMethod"] == "Electronic check")]
    combo_rate = combo["ChurnFlag"].mean()

    ui.section("二、治本的三件事", "单次促销只买时间，结构才决定流失率")
    st.markdown(
        f"""
1. **把月付客户往合约里赶**：月付流失率 {m2m_rate:.1%}，两年合约 {two_year_rate:.1%}。哪怕只转化 20% 的月付客户，
   流失率的结构性下降也远大于任何单次促销。
2. **前 6 个月是新客生死线**：在网 6 个月内流失率 {early_rate:.1%}（{int((df["tenure"] <= 6).sum()):,} 人）。
   新客入网 30 天内必须完成一次"价值确认"（装维回访 + 首月账单解释 + 首选增值包试用），把早期的茫然感按下去。
3. **光纤 + 电子支票是最差组合**：该组合流失率 {combo_rate:.1%}（{len(combo):,} 人）。光纤要抓网络质量，电子支票要推动自动扣款。
        """
    )

    ui.section("三、这份分析的边界", "面试被追问时主动交代，比被问出来强")
    st.markdown(
        """
- 数据是**单期快照**，没有时间轴，所有结论是关联而非因果，也没法做真实的时间外推验证；
- 没有客户行为日志（登录、投诉、工单），模型解释力有上限，AUC 0.84 已接近这份数据的天花板；
- 没有干预实验（A/B），"挽留能救回多少"只能用行业假设（30%）做情景测算，不能当承诺。
        """
    )

    ui.section(
        "四、预算—收益测算：这笔钱该打多少人",
        "按边际收益算，最优点往往小于「预算能打的人数」",
    )
    st.markdown(
        """
上面的三档是"风险等级"，不是"该花多少钱"。真到排预算时，问题是：
**给我 X 万元，触达多少人最划算？** 多触达一个人的边际收入是
`挽留率 × 流失概率 × 月费 × 12`，边际成本是单次触达成本；边际收入跌破成本时就该停手。
        """
    )
    c1, c2, c3 = st.columns(3)
    with c1:
        budget = st.number_input("年度挽留预算（元）", min_value=10_000, max_value=10_000_000,
                                 value=300_000, step=10_000)
    with c2:
        cost = st.slider("单次触达成本（元/人）", 5.0, 400.0, 60.0, 5.0,
                         help="只发短信约 5 元，电话外呼约 60~120 元；成本越高，最优触达量越小")
    with c3:
        save_rate = st.slider("挽留成功率假设", 0.05, 0.60, 0.30, 0.01,
                              help="行业经验值，需 A/B 实验验证；不是承诺")

    plan = simulate_budget(scored, budget, cost, save_rate)
    curve = gain_curve(scored, cost, save_rate)

    m1, m2, m3, m4 = st.columns(4)
    ui.kpi_cards([
        ("建议触达人数", f"{plan['触达人数']:,}", f"占客户 {plan['占客户比']:.1%}", "accent"),
        ("预计挽回年收入", f"{plan['期望挽回收入']:,.0f}", f"≈ {plan['期望挽回客户数']:.0f} 个客户", "ok"),
        ("净收益", f"{plan['净收益']:,.0f}", f"ROI {plan['ROI']:.1f}x"),
        ("命中率", f"{plan['命中率']:.1%}", f"覆盖 {plan['流失覆盖率']:.1%} 流失客户"),
    ], columns=4)

    st.caption(
        f"受限因素：**{plan['受限因素']}**。投入 {plan['投入']:,.0f} 元，"
        f"预算余量 {plan['预算余量']:,.0f} 元。单次触达成本越高，最优触达量越小——"
        f"把成本从 60 元拉到 200 元试试，建议名单会从四成客户收缩到不足一成。"
    )

    fig = go.Figure()
    fig.add_trace(go.Scatter(x=curve["触达人数"], y=curve["累计期望挽回收入"],
                             name="累计期望挽回收入", line=dict(color=COLOR_STAY, width=3)))
    fig.add_trace(go.Scatter(x=curve["触达人数"], y=curve["累计投入"],
                             name="累计投入", line=dict(color=COLOR_ACCENT, width=2, dash="dash")))
    fig.add_trace(go.Scatter(x=curve["触达人数"], y=curve["累计净收益"],
                             name="累计净收益", line=dict(color=COLOR_CHURN, width=3)))
    if plan["触达人数"] > 0:
        fig.add_vline(x=plan["触达人数"], line_dash="dot", line_color="#888",
                      annotation_text=f"建议触达 {plan['触达人数']:,} 人",
                      annotation_position="top left")
    fig.update_layout(title="触达规模—收益曲线（按流失概率降序累积）",
                      xaxis_title="触达人数", yaxis_title="金额（元）")
    _layout(fig, 420)
    st.plotly_chart(fig, use_container_width=True)

    st.markdown("**不同阈值下的情景对比**（同一套成本假设，让业务自己挑激进度）")
    st.dataframe(scenario_table(scored, cost, save_rate).round(2),
                 use_container_width=True, hide_index=True)
    st.caption(
        "读法：阈值越高名单越短、命中率越高但覆盖越少；净收益最大的一行就是「性价比最优」。"
        "阈值 0.37 是模型 F1 最优点，适合「既要准也要全」的场景；纯冲收入时可用更低的阈值。"
    )

    ui.section("五、导出：名单要能直接发给运营", "优先级 + 金额 + 动作，别人拿到就能打电话")
    top = scored[scored["RiskBand"] == "高风险"].sort_values("ChurnProbability", ascending=False)
    cols = ["customerID", "tenure", "Contract", "InternetService", "PaymentMethod",
            "MonthlyCharges", "ChurnProbability", "RiskBand"]
    st.dataframe(top[cols].head(50), use_container_width=True, hide_index=True)

    from src.app.exports import build_csv, build_workbook

    c1, c2 = st.columns(2)
    with c1:
        st.download_button(
            f"下载全部高风险客户（{len(top):,} 人，CSV）",
            top[cols].to_csv(index=False).encode("utf-8-sig"),
            file_name="high_risk_customers.csv", mime="text/csv",
        )
    with c2:
        st.download_button(
            "下载完整名单工作簿（Excel · 全量 7,043 人）",
            build_workbook(scored, meta, budget=budget, cost_per_contact=cost,
                           save_rate=save_rate),
            file_name="客户流失风险名单.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            help="含「风险名单 / 分层汇总 / 预算测算 / 口径说明」四个工作表，可直接发运营外呼",
        )
    st.caption("Excel 版按优先级编号，并给出年化价值与期望年损失，方便按预算决定先打谁。")
    st.caption(f"模型版本：{meta['model_name']}　阈值：{meta['threshold']:.3f}　"
               f"测试集 F1：{metrics['f1']:.4f}")
