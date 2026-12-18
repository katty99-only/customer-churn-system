# Power BI 看板构建手册（四页）

> 本手册把「数据接入 → 度量 → 四页版式」全部固化成可照做的步骤。
> 数据层与度量已在本仓库就绪，BI 端只剩拖拽。
>
> **为什么要手册**：本机 Power BI Desktop 属 WebView2 外壳，自动化工具读取其控件树会超时，
> 无法脚本化生成 `.pbix`。所有前置资产（语义层视图、DAX 库、版式规范、配色）都已备好，
> 按本手册操作约 15–20 分钟可产出成品 `.pbix`。

---

## 一、数据接入（二选一）

### 方案 A：CSV 直连（推荐，零驱动依赖）

1. `主页 → 获取数据 → 文本/CSV`
2. 选择 `D:\项目制作\customer-churn-system\data\processed\churn_clean.csv`
3. 编码选 **65001: Unicode (UTF-8)**，分隔符逗号，点「转换数据」
4. 在 Power Query 里确认：
   - `customerID` 文本、`tenure` 整数、`MonthlyCharges` / `TotalCharges` 小数
   - `ChurnFlag` 整数、`Churn` 文本（保留，用于图例显示"是/否"）
5. 关闭并应用

### 方案 B：MySQL 语义层（需 MySQL Connector/NET）

1. 先装 MySQL Connector/NET（写 C 盘，会破坏本项目"C 盘零写入"约定，故默认不选）
2. `获取数据 → MySQL 数据库`，服务器 `127.0.0.1:3307`，数据库 `churn_analytics`
3. 选择 `bi_fact_customer`、`bi_dim_contract`、`bi_dim_internet`、`bi_dim_payment`、
   `bi_dim_tenure`（即 `sql/04_powerbi_views.sql` 建好的星型结构）
4. 建立关系：四张 dim 的键 → fact 同名字段（多对一、单一筛选方向）
5. 用 PowerShell 快速验证视图是否就绪：`python scripts/build_bi_views.py`

> 两种方案字段名一致，DAX 与版式通用。方案 A 是单表模型，方案 B 是星型模型。

---

## 二、度量值

打开 `powerbi/measures.dax`，逐条「新建度量值」粘贴。核心 8 个：

| 度量名 | 口径 |
|---|---|
| 客户数 | `COUNTROWS('churn_clean')` |
| 流失客户数 | `CALCULATE([客户数], ChurnFlag = 1)` |
| 流失率 | `DIVIDE([流失客户数], [客户数])` |
| 月度收入 | `SUM(MonthlyCharges)` |
| 流失客户月度收入 | `CALCULATE([月度收入], ChurnFlag = 1)` |
| 年化流失金额 | `[流失客户月度收入] * 12` |
| ARPU | `DIVIDE([月度收入], [客户数])` |
| 平均在网月数 | `AVERAGE(tenure)` |

**对账基线**（做完先自查，数字对不上说明筛选或关系错了）：

| 指标 | 真值 |
|---|---|
| 客户数 | 7,043 |
| 流失客户数 | 1,869 |
| 流失率 | 26.54% |
| 月度收入 | 456,116.60 |
| 流失客户月度收入 | 139,130.85 |
| ARPU | 64.76 |
| 平均在网月数 | 32.37 |

---

## 三、配色与字体（统一视觉）

| 用途 | 色值 |
|---|---|
| 流失 / 风险 / 告警 | `#D64545` |
| 留存 / 中性数据 | `#4C6E91` |
| 强调 / 中风险 | `#E8A33D` |
| 背景 | `#FFFFFF` |
| 次级背景 | `#F4F6F9` |
| 正文文字 | `#2B2B2B` |

字体统一 **Microsoft YaHei**；卡片圆角 8px；页面边距 16px；标题字号 20，正文 11。

---

## 四、四页版式

### 第 1 页 · 经营总览

| 区域 | 视觉对象 | 字段 / 度量 |
|---|---|---|
| 顶部 KPI 带（5 卡） | 卡片图 | 客户数、流失率、月度收入、ARPU、平均在网月数 |
| 左上 | 折线+柱（组合图） | 轴：TenureBucket；柱：客户数；线：流失率 |
| 右上 | 环形图 | 图例：Contract；值：客户数 |
| 中 | 条形图（横） | 轴：InternetService；值：流失率；按流失率降序 |
| 右下 | 卡片 + 文本 | 年化流失金额（`[年化流失金额]`，格式 ¥#,##0） |

标题文案：**"我们在为谁流失付钱"**，副标题写数据口径与时间（2026-12 快照）。

### 第 2 页 · 客户结构

| 区域 | 视觉对象 | 字段 |
|---|---|---|
| 左 | 矩阵（热力） | 行：Contract；列：InternetService；值：流失率（背景色阶 红→白） |
| 右 | 100% 堆积条形 | 轴：PaymentMethod；图例：Churn（Yes/No） |
| 下左 | 柱状 | 轴：ValueSegment；值：客户数 + 收入结构占比（次坐标轴） |
| 下右 | 散点 | X：tenure；Y：MonthlyCharges；图例：ChurnFlag；大小：TotalCharges |

切片器：`Contract`、`InternetService`、`tenure`（区间）、`ValueSegment`，放在页面左侧竖排。

### 第 3 页 · 流失归因

| 区域 | 视觉对象 | 内容 |
|---|---|---|
| 上 | 条形图（横） | SHAP 特征重要性 TOP10（数据源 `reports/feature_importance.csv`，需追加导入为第二张表） |
| 中左 | 柱状 | 各 TenureBucket 的流失率（标注数值） |
| 中右 | 柱状 | 各 ServiceCount 的流失率 |
| 下 | 表格 | 维度 × 客户数 × 流失率 × 流失客户月费，条件格式数据条 |

说明文字（必写）：**"SHAP 反映模型的关联贡献，不是因果；单期快照无法证明加装某项服务就能降低流失。"**

### 第 4 页 · 风险名单（需追加 `reports/top200_risk_customers.csv`）

| 区域 | 视觉对象 | 内容 |
|---|---|---|
| 上 | 三卡 | 高风险客户数、高风险命中率、高风险收入敞口（DAX 已备） |
| 中 | 表格 | customerID、tenure、Contract、MonthlyCharges、ChurnProbability、RiskBand；按概率降序 |
| 下 | 条形 | 风险分层 × 客户数（低/中/高） |

---

## 五、验收清单

- [ ] 数据刷新后 KPI 与上表真值一致（差 1 人都不行）
- [ ] 四页无空图、无 "Blank" 轴成员
- [ ] 切片器联动三页以上
- [ ] 数值格式：流失率 1 位小数百分比、金额千分位
- [ ] 导出 `reports/powerbi/page1.png` ~ `page4.png` 截图
- [ ] 保存为 `powerbi/churn_dashboard.pbix`，并「文件 → 导出 → Power BI 模板」留一份 `.pbit`
- [ ] 在 `PROJECT_PROGRESS.md` 记录构建日期与刷新耗时

---

## 六、已知限制

1. 数据是单期快照，**没有日期列**，所以看板不做同比环比；
   若后续拿到月度快照，需补一张 `dim_date` 并把事实表按月份累加。
2. 风险名单页依赖模型打分结果，模型重训后需重新导出 CSV 再刷新。
3. Power BI 与 Streamlit 的指标口径同源（都来自 `churn_clean` / `bi_fact_customer`），
   若两边数字不一致，优先怀疑筛选上下文，而不是数据。
