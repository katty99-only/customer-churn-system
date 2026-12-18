# 探索性数据分析结论（阶段四）

> 所有数字均由 `python -m src.analysis.eda` 在本数据集上实际计算得出。
> 本数据为截面快照，以下均为**关联**证据，不等于因果。

## 1. 客户整体情况

- 客户总数 **7,043**，其中流失 **1,869** 人，留存 5,174 人。
- 整体流失率 **26.54%**，约每 4 个客户就有 1 个流失。

## 2. 客户属性

- **性别**：Female 26.9%、Male 26.2%
- **是否老年**：Yes 41.7%、No 23.6%
- **是否有伴侣**：No 33.0%、Yes 19.7%
- **是否有家属**：No 31.3%、Yes 15.4%

> 性别差异极小（约 0.8 个百分点），基本不具备区分力；老年客户、无伴侣、无家属群体的流失率显著高于均值。

## 3. 合同、付款与服务

- **合同类型**：Month-to-month 42.7%、One year 11.3%、Two year 2.8%
- **付款方式**：Electronic check 45.3%、Mailed check 19.1%、Bank transfer (automatic) 16.7%、Credit card (automatic) 15.2%
- **互联网服务**：Fiber optic 41.9%、DSL 19.0%、No 7.4%
- **电子账单**：Yes 33.6%、No 16.3%

## 4. 生命周期与费用

- 在网时长与流失率呈明显单调递减：54.27% → 8.5%（最长区间）。
- 月费区间流失率：低档(<35) 10.9%、中低档(35-70) 23.6%、中高档(70-90) 38.0%、高档(>=90) 32.9%
- 与流失相关性最强的数值变量：ContractMonths -0.395、tenure -0.352、TotalCharges -0.198、MonthlyCharges +0.193

## 5. 客户分群

### 5.1 业务价值分层（可解释口径）

| 分层 | 客户数 | 客户占比 | 流失率 | 平均在网月数 | 平均月费 | 收入占比 |
|---|---|---|---|---|---|---|
| C-低价值 | 3,672 | 52.1% | 33.8% | 15.5 | $48.45 | 12.4% |
| B-中价值 | 1,723 | 24.5% | 22.3% | 40.1 | $71.08 | 27.6% |
| A-高价值 | 1,648 | 23.4% | 14.8% | 62.0 | $94.50 | 60.0% |

> **口径声明**：本数据没有订单频次（F）与最近消费时间（R），因此这不是标准 RFM，而是「累计贡献 M + 生命周期 L」的二维分层，用于回答"谁最值钱、谁在流失"。

### 5.2 K-Means 聚类（数据驱动）

以 tenure / MonthlyCharges / TotalCharges 标准化后聚类。**轮廓系数最优 k=2**（silhouette=0.4813）。

| 簇 | 客户数 | 流失率 | 平均在网月数 | 平均月费 | 平均累计费用 | 平均服务数 |
|---|---|---|---|---|---|---|
| 0 | 4,682 | 31.4% | 20.0 | $52.16 | $866 | 2.32 |
| 1 | 2,361 | 16.9% | 56.9 | $89.76 | $5,084 | 5.43 |

> k=2 在统计上最干净（本质是“老客户 / 新客户”），但对运营分层帮助有限。

**业务可用分群（k=4）**，用于差异化触达：

| 簇 | 客户数 | 流失率 | 平均在网月数 | 平均月费 | 平均累计费用 | 平均服务数 | 平均合同月数 |
|---|---|---|---|---|---|---|---|
| 2 | 2,276 | 48.2% | 15.4 | $80.78 | $1,251 | 3.45 | 2.8 |
| 0 | 1,703 | 24.7% | 10.2 | $31.78 | $302 | 1.42 | 5.3 |
| 1 | 1,904 | 15.4% | 59.5 | $93.31 | $5,549 | 5.71 | 14.4 |
| 3 | 1,160 | 5.0% | 53.6 | $34.91 | $1,836 | 2.19 | 16.8 |

> 取舍说明：轮廓系数只衡量簇内紧凑度，不衡量商业可用性。k=2 的轮廓系数更高，但所有客户被压成两类无法指导运营；k=4 牺牲一点统计指标，换来 4 个可命名、可执行、可考核的客户群。

## 6. 图表清单

- `reports/figures/00_architecture.png`
- `reports/figures/01_overview.png`
- `reports/figures/02_distributions.png`
- `reports/figures/03_attributes.png`
- `reports/figures/04_contract_payment_service.png`
- `reports/figures/05_service_heatmap.png`
- `reports/figures/06_lifecycle.png`
- `reports/figures/07_totalcharges_dist.png`
- `reports/figures/08_value_segments.png`
- `reports/figures/09_kmeans_selection.png`
- `reports/figures/10_kmeans_clusters.png`
- `reports/figures/11_correlation.png`
- `reports/figures/12_confusion_matrix.png`
- `reports/figures/13_roc_pr_curves.png`
- `reports/figures/14_threshold_tradeoff.png`
- `reports/figures/15_shap_summary.png`
- `reports/figures/16_feature_importance.png`
- `reports/figures/17_shap_local.png`
- `reports/figures/18_roi_gain_curve.png`