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
from src.app.roi import gain_curve, scenario_table, simulate_budget

COLOR_CHURN = "#D64545"
COLOR_STAY = "#4C6E91"
COLOR_ACCENT = "#E8A33D"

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


def _layout(fig: go.Figure, height: int = 380) -> go.Figure:
    fig.update_layout(
        height=height,
        margin=dict(l=10, r=10, t=48, b=10),
        font=dict(family="Microsoft YaHei, sans-serif", size=13),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0),
        plot_bgcolor="white",
    )
    return fig


def kpi_row(items: list[tuple[str, str, str | None]]) -> None:
    cols = st.columns(len(items))
    for col, (label, value, hint) in zip(cols, items):
        with col:
            st.metric(label, value, help=hint)


# --------------------------------------------------------------------------- 1
def page_intro() -> None:
    st.title("客户流失分析及预测系统")
    st.caption("IBM Telco Customer Churn · 7,043 客户 · 21 字段 · 2026-12")

    st.markdown(
        """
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

1. **流失是结构性的，不是偶发的**：月付合同流失率 42.7%，两年合约只有 2.8%，相差 15 倍。
2. **早期是最危险的窗口**：在网 0–6 个月的客户流失率 54.3%，熬过两年降到 8.5%。
3. **高风险人群高度集中**：模型打分最高的 10% 客户里 77.3% 真的流失了，
   只打这一批人就能覆盖近三成的流失客户，效率是随机触达的 2.9 倍。
        """
    )

    df, source = load_customers()
    st.info(f"当前数据来源：**{source}**　｜　{len(df):,} 位客户　｜　流失率 {df['ChurnFlag'].mean():.2%}")


# --------------------------------------------------------------------------- 2
def page_overview() -> None:
    st.title("数据概览")
    df, source = load_customers()

    kpi_row([
        ("客户总数", f"{len(df):,}", "样本内去重的独立客户"),
        ("整体流失率", f"{df['ChurnFlag'].mean():.2%}", f"已流失 {int(df['ChurnFlag'].sum()):,} 人"),
        ("月度收入池", f"{df['MonthlyCharges'].sum():,.0f}", "全部在网客户月费合计"),
        ("平均在网时长", f"{df['tenure'].mean():.1f} 月", f"中位数 {df['tenure'].median():.0f} 月"),
        ("人均累计贡献", f"{df['TotalCharges'].mean():,.0f}", "历史累计费用均值"),
    ])
    st.caption(f"数据来源：{source}")

    st.subheader("客户结构")
    c1, c2, c3 = st.columns(3)
    for col, holder in [("Contract", c1), ("InternetService", c2), ("PaymentMethod", c3)]:
        g = (df.groupby(col, observed=True)
               .agg(客户数=("customerID", "size"), 流失率=("ChurnFlag", "mean"))
               .reset_index().sort_values("客户数"))
        fig = go.Figure()
        fig.add_trace(go.Bar(y=g[col], x=g["客户数"], orientation="h", name="客户数",
                             marker_color=COLOR_STAY, text=g["客户数"], textposition="outside"))
        fig.add_trace(go.Scatter(y=g[col], x=g["流失率"], mode="markers+text", name="流失率",
                                 marker=dict(size=11, color=COLOR_CHURN),
                                 text=[f"{v:.1%}" for v in g["流失率"]],
                                 textposition="middle right", xaxis="x2"))
        fig.update_layout(
            xaxis=dict(title="客户数"),
            xaxis2=dict(overlaying="x", side="top", showgrid=False, tickformat=".0%",
                        range=[0, max(g["流失率"]) * 1.6 + 0.02]),
            title=_lbl(col), showlegend=False, bargap=0.35,
            margin=dict(l=10, r=10, t=60, b=10), height=330,
            font=dict(family="Microsoft YaHei, sans-serif", size=12),
        )
        holder.plotly_chart(fig, use_container_width=True)

    st.subheader("在网时长与月费分布")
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
    st.title("流失分析")
    df, _ = load_customers()

    st.markdown("先选维度，再看该维度下各客群的流失率与规模。")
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
    with c1:
        fig = go.Figure(go.Bar(
            x=g[dim].astype(str), y=g["流失率"], marker_color=COLOR_CHURN,
            text=[f"{v:.1%}" for v in g["流失率"]], textposition="outside",
            customdata=g[["客户数", "流失人数"]],
            hovertemplate="%{x}<br>流失率 %{y:.1%}<br>客户数 %{customdata[0]}<br>流失 %{customdata[1]}<extra></extra>",
        ))
        fig.add_hline(y=df["ChurnFlag"].mean(), line_dash="dash", line_color="#888888",
                      annotation_text=f"整体 {df['ChurnFlag'].mean():.1%}", annotation_position="top left")
        fig.update_layout(title=f"各{_lbl(dim)}流失率对比", yaxis_tickformat=".0%", showlegend=False,
                          yaxis_title="流失率", xaxis_title=_lbl(dim))
        _layout(fig, 420)
        st.plotly_chart(fig, use_container_width=True)
    with c2:
        fig = px.pie(g, names=g[dim].astype(str), values="客户数", hole=0.55,
                     color_discrete_sequence=[COLOR_STAY, COLOR_CHURN, COLOR_ACCENT,
                                              "#5B8C5A", "#7D6B91", "#3E7C8C"])
        fig.update_layout(title=f"{_lbl(dim)}客户规模占比")
        _layout(fig, 420)
        c2.plotly_chart(fig, use_container_width=True)

    st.dataframe(
        g.assign(流失率=g["流失率"].map(lambda v: f"{v:.2%}"), 月费池=g["月费池"].round(2)),
        use_container_width=True, hide_index=True,
    )

    st.subheader("交叉分析：合同类型 × 网络服务")
    pivot_rate = df.pivot_table(index="Contract", columns="InternetService",
                                values="ChurnFlag", aggfunc="mean")
    pivot_cnt = df.pivot_table(index="Contract", columns="InternetService",
                               values="ChurnFlag", aggfunc="size")
    fig = px.imshow(pivot_rate, text_auto=".1%", color_continuous_scale="Reds", aspect="auto",
                    labels=dict(color="流失率"))
    fig.update_traces(customdata=pivot_cnt.values,
                      hovertemplate="合同 %{y}<br>网络 %{x}<br>流失率 %{z:.2%}<br>客户数 %{customdata}<extra></extra>")
    fig.update_layout(title="流失率热力（悬停看样本量）")
    _layout(fig, 380)
    st.plotly_chart(fig, use_container_width=True)

    st.subheader("自定义筛选下钻")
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
        st.warning("当前筛选条件下没有客户。")


# --------------------------------------------------------------------------- 4
def page_segments() -> None:
    st.title("客户分群")
    df, _ = load_customers()

    st.markdown(
        """
按 **价值（历史累计贡献）** 分三层，交叉看流失率，用来判断"最该守的是谁"。

> 说明：数据里没有最近一次消费时间和消费频次字段，所以这里不是标准 RFM，
> 只做「价值 M × 生命周期 L」二维分层，命名上不冒充 RFM。
        """
    )
    seg = (df.groupby("ValueSegment", observed=True)
             .agg(客户数=("customerID", "size"), 流失率=("ChurnFlag", "mean"),
                  月费合计=("MonthlyCharges", "sum"), 人均累计=("TotalCharges", "mean"))
             .reset_index())
    seg["客户占比"] = seg["客户数"] / len(df)
    seg["收入占比"] = seg["月费合计"] / seg["月费合计"].sum()

    c1, c2 = st.columns(2)
    with c1:
        fig = go.Figure()
        fig.add_trace(go.Bar(x=seg["ValueSegment"], y=seg["客户数"], name="客户数",
                             marker_color=COLOR_STAY, text=seg["客户数"], textposition="outside"))
        fig.add_trace(go.Scatter(x=seg["ValueSegment"], y=seg["流失率"], name="流失率", yaxis="y2",
                                 mode="lines+markers+text", marker=dict(size=13, color=COLOR_CHURN),
                                 text=[f"{v:.1%}" for v in seg["流失率"]], textposition="top center"))
        fig.update_layout(title="价值分层：规模 vs 流失率",
                          yaxis=dict(title="客户数"),
                          yaxis2=dict(title="流失率", overlaying="y", side="right",
                                      tickformat=".0%", showgrid=False))
        _layout(fig, 400)
        c1.plotly_chart(fig, use_container_width=True)
    with c2:
        fig = px.bar(seg, x="ValueSegment", y="收入占比",
                     text=seg["收入占比"].map(lambda v: f"{v:.1%}"), color="ValueSegment",
                     color_discrete_sequence=[COLOR_STAY, COLOR_ACCENT, COLOR_CHURN])
        fig.update_layout(title="各层收入贡献占比", yaxis_tickformat=".0%", showlegend=False,
                          yaxis_title="月费占比", xaxis_title="价值分层")
        _layout(fig, 400)
        c2.plotly_chart(fig, use_container_width=True)

    st.dataframe(seg.round(4), use_container_width=True, hide_index=True)

    st.subheader("生命周期 × 价值 矩阵")
    grid = df.pivot_table(index="TenureBucket", columns="ValueSegment",
                          values="ChurnFlag", aggfunc="mean")
    cnt = df.pivot_table(index="TenureBucket", columns="ValueSegment",
                         values="ChurnFlag", aggfunc="size")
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
    st.title("流失预测")
    model, meta = load_model(), load_meta()
    thr = meta["threshold"]

    tab1, tab2 = st.tabs(["单个客户打分", "批量打分"])

    with tab1:
        c1, c2, c3 = st.columns(3)
        with c1:
            tenure = st.slider("在网时长（月）", 0, 72, 2)
            contract = st.selectbox("合同类型", ["Month-to-month", "One year", "Two year"])
            internet = st.selectbox("网络服务", ["Fiber optic", "DSL", "No"])
            monthly = st.slider("月费", 18.0, 120.0, 95.0, 0.25)
        with c2:
            payment = st.selectbox("付款方式", ["Electronic check", "Mailed check",
                                              "Bank transfer (automatic)", "Credit card (automatic)"])
            tech = st.selectbox("技术支持", ["No", "Yes", "No internet service"])
            security = st.selectbox("在线安全", ["No", "Yes", "No internet service"])
            paperless = st.selectbox("电子账单", ["Yes", "No"])
        with c3:
            gender = st.selectbox("性别", ["Female", "Male"])
            senior = st.selectbox("是否老年", [0, 1], format_func=lambda v: "是" if v else "否")
            partner = st.selectbox("是否有伴侣", ["No", "Yes"])
            dependents = st.selectbox("是否有家属", ["No", "Yes"])

        with st.expander("更多字段（影响较小，可用默认值）"):
            d1, d2, d3 = st.columns(3)
            phone = d1.selectbox("电话服务", ["Yes", "No"])
            multi = d2.selectbox("多线路", ["No", "Yes", "No phone service"])
            backup = d3.selectbox("在线备份", ["No", "Yes", "No internet service"])
            d4, d5, d6 = st.columns(3)
            protect = d4.selectbox("设备保护", ["No", "Yes", "No internet service"])
            tv = d5.selectbox("流媒体电视", ["No", "Yes", "No internet service"])
            movies = d6.selectbox("流媒体电影", ["No", "Yes", "No internet service"])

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
            fig.update_layout(height=300, margin=dict(l=20, r=20, t=50, b=10))
            st.plotly_chart(fig, use_container_width=True)
            st.caption(f"判定阈值 {thr:.2f}（训练集 OOF 上 F1 最优点），阈值线已在仪表盘标出。")

        with c2:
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
            st.metric("预估年化价值", f"{monthly * 12:,.0f}",
                      help="该客户一年能带来的收入，是挽回预算上限的参考")

        st.subheader("为什么会流失（SHAP 局部解释）")
        st.caption("红色向右＝推高流失概率；蓝色向左＝拉低流失概率。只显示影响最大的 8 项。")
        try:
            import shap

            pre, clf = model.named_steps["preprocessor"], model.named_steps["classifier"]
            names = list(pre.get_feature_names_out())
            sv = shap.TreeExplainer(clf).shap_values(pre.transform(X))
            sv = sv[1] if isinstance(sv, list) else sv
            contrib = pd.Series(sv[0], index=names).sort_values()
            pick = pd.concat([contrib.head(4), contrib.tail(4)]).sort_values()
            fig = go.Figure(go.Bar(
                x=pick.values, y=pick.index, orientation="h",
                marker_color=[COLOR_CHURN if v > 0 else COLOR_STAY for v in pick.values],
                text=[f"{v:+.3f}" for v in pick.values], textposition="outside",
            ))
            fig.update_layout(title="该客户的流失驱动因素", xaxis_title="SHAP 值", yaxis_title="",
                              showlegend=False)
            _layout(fig, 380)
            st.plotly_chart(fig, use_container_width=True)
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
            _render_batch(score_frame(clean(raw)[0]))
        if up is not None:
            try:
                from src.data.data_cleaning import clean

                _render_batch(score_frame(clean(pd.read_csv(up))[0]))
            except Exception as exc:  # noqa: BLE001
                st.error(f"处理失败：{exc}")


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
                        "ChurnProbability", "RiskBand"] if c in show.columns]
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
    st.title("模型评估")
    metrics, meta = load_metrics(), load_meta()

    st.markdown(
        f"最优模型 **{meta['model_name']}**，5 折交叉验证按 PR-AUC 择优；"
        f"测试集 {metrics['n_test']:,} 人**只评估一次**，阈值 {meta['threshold']:.3f} 在训练集 OOF 上确定。"
    )
    kpi_row([
        ("ROC-AUC", f"{metrics['roc_auc']:.4f}", "排序能力"),
        ("PR-AUC", f"{metrics['pr_auc']:.4f}", f"随机基线仅 {metrics['churn_rate']:.3f}"),
        ("精确率", f"{metrics['precision']:.4f}", "触达名单的命中率"),
        ("召回率", f"{metrics['recall']:.4f}", "流失客户被提前捞出的比例"),
        ("F1", f"{metrics['f1']:.4f}", None),
    ])

    c1, c2 = st.columns(2)
    c1.image(str(FIG_DIR / "13_roc_pr_curves.png"), caption="ROC 与 PR 曲线")
    c2.image(str(FIG_DIR / "12_confusion_matrix.png"), caption="混淆矩阵")

    st.subheader("模型对比（5 折交叉验证）")
    st.dataframe(load_model_comparison().round(4), use_container_width=True, hide_index=True)

    c1, c2 = st.columns(2)
    c1.image(str(FIG_DIR / "14_threshold_tradeoff.png"), caption="阈值—指标权衡与概率校准")
    c2.image(str(FIG_DIR / "15_shap_summary.png"), caption="SHAP 全局特征影响")

    st.subheader("十分位提升")
    lift = load_lift()
    st.dataframe(lift.round(4), use_container_width=True, hide_index=True)
    st.markdown(
        f"""
- 最高风险十分位（D1）流失率 **{lift['流失率'].iloc[0]:.2%}**，是最低十分位（D10）的
  **{lift['流失率'].iloc[0] / max(lift['流失率'].iloc[-1], 1e-9):.0f} 倍**；
- 只打前 4 个十分位（40% 客户）就能覆盖 **{lift['累计捕获率'].iloc[3]:.1%}** 的流失客户。
        """
    )

    st.image(str(FIG_DIR / "16_feature_importance.png"), caption="全局特征重要性 TOP15")


# --------------------------------------------------------------------------- 7
def page_advice() -> None:
    st.title("业务建议")
    df, _ = load_customers()
    metrics, meta = load_metrics(), load_meta()
    scored = score_frame(df)
    churn_mrr = scored.loc[scored["ChurnFlag"] == 1, "MonthlyCharges"].sum()

    st.markdown(
        f"""
### 一、钱在哪里流失

当前客户池月费合计 **{df['MonthlyCharges'].sum():,.0f}**，其中已流失客户的月费是 **{churn_mrr:,.0f}**，
年化约 **{churn_mrr * 12 / 10000:.1f} 万**。这不是抽象比例，是可以直接对账的收入缺口。

### 二、按风险分层分配动作

模型把客户分成三档，建议动作与预算按档位差异化：
        """
    )
    band = (scored.groupby("RiskBand", observed=True)
              .agg(客户数=("customerID", "size"), 实际流失率=("ChurnFlag", "mean"),
                   月费合计=("MonthlyCharges", "sum")).reset_index())
    band["客户占比"] = band["客户数"] / len(scored)
    st.dataframe(band.round(4), use_container_width=True, hide_index=True)
    st.markdown(
        """
| 档位 | 判定 | 建议动作 | 预算分配 |
| --- | --- | --- | --- |
| 高风险 | 概率 ≥ 60% | 24 小时内电话外呼 + 主管二次跟进 + 折扣换约 | 60% |
| 中风险 | 阈值 ~ 60% | 短信/推送 + 优惠券 + 引导签年度合约 | 30% |
| 低风险 | < 阈值 | 只做常规维护与升级销售，不打扰 | 10% |

### 三、治本的三件事

1. **把月付客户往合约里赶**：月付流失率 42.7%，两年合约 2.8%。哪怕只转化 20% 的月付客户，
   流失率的结构性下降也远大于任何单次促销。
2. **前 6 个月是新客生死线**：0–6 月流失率 54.3%。新客入网 30 天内必须完成一次"价值确认"
   （装维回访 + 首月账单解释 + 首选增值包试用），把早期的茫然感按下去。
3. **光纤 + 电子支票是最差组合**：交叉流失率 54.6%。光纤要抓网络质量，电子支票要推动自动扣款。

### 四、这份分析的边界

- 数据是**单期快照**，没有时间轴，所有结论是关联而非因果，也没法做真实的时间外推验证；
- 没有客户行为日志（登录、投诉、工单），模型解释力有上限，AUC 0.84 已接近这份数据的天花板；
- 没有干预实验（A/B），"挽留能救回多少"只能用行业假设（30%）做情景测算，不能当承诺。
        """
    )

    st.subheader("五、预算—收益测算：这笔钱该打多少人")
    st.markdown(
        """
上面的三档是"风险等级"，不是"该花多少钱"。真到排预算时，问题是：
**给我 X 万元，触达多少人最划算？** 下面按边际收益算——多触达一个人的边际收入是
`挽留率 × 流失概率 × 月费 × 12`，边际成本是单次触达成本；边际收入跌破成本时就该停手，
所以"最优触达量"往往小于"预算能打的人数"。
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
    m1.metric("建议触达人数", f"{plan['触达人数']:,}",
              f"占客户 {plan['占客户比']:.1%}")
    m2.metric("预计挽回年收入", f"{plan['期望挽回收入']:,.0f} 元",
              f"≈ {plan['期望挽回客户数']:.0f} 个客户")
    m3.metric("净收益", f"{plan['净收益']:,.0f} 元", f"ROI {plan['ROI']:.1f}x")
    m4.metric("命中率", f"{plan['命中率']:.1%}",
              f"覆盖 {plan['流失覆盖率']:.1%} 流失客户", delta_color="off")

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
                      xaxis_title="触达人数", yaxis_title="金额（元）",
                      template="plotly_white", height=420,
                      legend=dict(orientation="h", y=1.12))
    st.plotly_chart(fig, use_container_width=True)

    st.markdown("**不同阈值下的情景对比**（同一套成本假设，让业务自己挑激进度）")
    st.dataframe(scenario_table(scored, cost, save_rate).round(2),
                 use_container_width=True, hide_index=True)
    st.caption(
        "读法：阈值越高名单越短、命中率越高但覆盖越少；净收益最大的一行就是「性价比最优」。"
        "阈值 0.37 是模型 F1 最优点，适合「既要准也要全」的场景；纯冲收入时可用更低的阈值。"
    )

    st.subheader("导出：高风险客户名单")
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
            help="含「风险名单 / 分层汇总 / 口径说明」三个工作表，可直接发运营外呼",
        )
    st.caption("Excel 版按优先级编号，并给出年化价值与期望年损失，方便按预算决定先打谁。")
    st.caption(f"模型版本：{meta['model_name']}　阈值：{meta['threshold']:.3f}　"
               f"测试集 F1：{metrics['f1']:.4f}")
