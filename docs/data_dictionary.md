# 数据字典（Data Dictionary）

**数据集**：IBM Telco Customer Churn
**文件**：`data/raw/Telco-Customer-Churn.csv`
**规模**：7,043 行 × 21 列（一行 = 一个客户，一个时点的快照，非时序交易明细）
**SHA-256**：`16320C9C1EC72448DB59AA0A26A0B95401046BEF5D02FD3AEB906448E3055E91`
**更新日期**：2026-12-18（本文所有取值分布均由 `scripts/00_inspect_raw.py` 实测得出）

---

## 一、字段总览

| # | 字段名 | 原始类型 | 业务含义 | 取值域（实测） | 建议分析类型 |
|---|---|---|---|---|---|
| 1 | customerID | 字符串 | 客户唯一编号 | 7,043 个不同值，无重复 | 主键，**禁止入模** |
| 2 | gender | 类别 | 性别 | Male 3,555 / Female 3,488 | 类别（二元） |
| 3 | SeniorCitizen | 整数(0/1) | 是否老年客户 | 0 = 5,901 / 1 = 1,142 | 类别（二元） |
| 4 | Partner | 类别 | 是否有伴侣 | No 3,641 / Yes 3,402 | 类别（二元） |
| 5 | Dependents | 类别 | 是否有受抚养人 | No 4,933 / Yes 2,110 | 类别（二元） |
| 6 | tenure | 整数 | 已成为客户月数 | 0 ~ 72，均值 32.37，中位数 29 | 数值（右偏） |
| 7 | PhoneService | 类别 | 是否开通电话服务 | Yes 6,361 / No 682 | 类别（二元） |
| 8 | MultipleLines | 类别 | 是否多线路 | No 3,390 / Yes 2,971 / No phone service 682 | 类别（三元，含"不适用"） |
| 9 | InternetService | 类别 | 互联网服务类型 | Fiber optic 3,096 / DSL 2,421 / No 1,526 | 类别（三元） |
| 10 | OnlineSecurity | 类别 | 是否订购在线安全 | No 3,498 / Yes 2,019 / No internet service 1,526 | 类别（三元，含"不适用"） |
| 11 | OnlineBackup | 类别 | 是否订购在线备份 | No 3,088 / Yes 2,429 / No internet service 1,526 | 类别（三元，含"不适用"） |
| 12 | DeviceProtection | 类别 | 是否订购设备保护 | No 3,095 / Yes 2,422 / No internet service 1,526 | 类别（三元，含"不适用"） |
| 13 | TechSupport | 类别 | 是否订购技术支持 | No 3,473 / Yes 2,044 / No internet service 1,526 | 类别（三元，含"不适用"） |
| 14 | StreamingTV | 类别 | 是否订购电视流媒体 | No 2,810 / Yes 2,707 / No internet service 1,526 | 类别（三元，含"不适用"） |
| 15 | StreamingMovies | 类别 | 是否订购电影流媒体 | No 2,785 / Yes 2,732 / No internet service 1,526 | 类别（三元，含"不适用"） |
| 16 | Contract | 类别 | 合同类型 | Month-to-month 3,875 / Two year 1,695 / One year 1,473 | 类别（有序） |
| 17 | PaperlessBilling | 类别 | 是否电子账单 | Yes 4,171 / No 2,872 | 类别（二元） |
| 18 | PaymentMethod | 类别 | 付款方式 | Electronic check 2,365 / Mailed check 1,612 / Bank transfer (automatic) 1,544 / Credit card (automatic) 1,522 | 类别（四元） |
| 19 | MonthlyCharges | 浮点 | 当前月度费用（美元） | 18.25 ~ 118.75，1,585 个不同值 | 数值（连续） |
| 20 | TotalCharges | 字符串→浮点 | 累计总费用（美元） | 18.80 ~ 8,684.80；**11 条为空字符串** | 数值（连续） |
| 21 | Churn | 类别 | 是否流失（标签） | No 5,174 / Yes 1,869 → **流失率 26.54%** | 目标变量 |

---

## 二、字段业务说明与建模注意事项

### 1. customerID
纯标识符，与流失无因果关系。**建模时必须剔除**，仅用于主键、去重校验与结果回写。

### 2. 人口属性（gender / SeniorCitizen / Partner / Dependents）
- `SeniorCitizen` 用 0/1 编码，与其他 Yes/No 字段编码风格不一致，清洗时统一转为 `Yes/No` 便于业务解读（建模时再编码为 0/1）。
- 这 4 个字段是**静态属性**，通常与流失相关性弱；若分析发现某群体流失率显著偏高，可作为分层运营依据，但不能推断因果。

### 3. tenure（在网月数）
- 最小值 0 = 当月新入网客户，共 11 人 → **与 TotalCharges 空值完全对应**。
- 右偏分布，业务上应分箱（0-6 / 7-12 / 13-24 / 25-48 / 49-72 月）后再计算流失率，避免单点噪声。
- 强业务含义：tenure 是"客户生命周期长度"，与流失强负相关属于预期，但要区分"存活时长"与"流失风险"的时序关系（本数据为截面快照，无法做真正的生存分析，需在报告中说明）。

### 4. 服务类字段（PhoneService 至 StreamingMovies）
- 6 个增值服务字段含 `No internet service`，其数量均恰为 1,526 = `InternetService = No` 的客户数 —— **这是一致性特征，不是缺失**。
- 清洗策略：保留原值用于业务分析；建模时可合并为 `No`（表示未使用该服务），并另设 `has_internet` 标志位，避免"未购买"与"无网络"混为一谈。两种编码方案将在阶段五做对比验证。

### 5. Contract（合同类型）
- 有序类别：Month-to-month < One year < Two year。
- 这是本数据集中**业务可干预性最强**的字段（可通过续约优惠引导长合约），报告中需重点展开。

### 6. 费用字段（MonthlyCharges / TotalCharges）
- `TotalCharges` 的 11 个空字符串全部对应 `tenure = 0`（新客户尚未产生累计账单），属于**业务合理缺失**，不是录入错误。
  - 处理方案：填充为 0（更符合"累计已收费用"的业务含义），并在数据质量报告中记录影响面（11/7043 = 0.16%）。
- `MonthlyCharges × tenure` 与 `TotalCharges` 的中位相对偏差 2.00%，有 1,371 行偏差 > 5%。原因：MonthlyCharges 是**当前**资费，TotalCharges 是**历史累计**，客户中途改过套餐。因此**不得**用 `MonthlyCharges × tenure` 反推或"修正" TotalCharges。

### 7. Churn（目标变量）
- 二分类，正类（Yes）占 26.54%，属于**中度类别不平衡**（约 1:2.77）。
- 建模时不能只看 Accuracy：全部预测为"不流失"也有 73.46% 的准确率。必须看 Recall / F1 / PR-AUC。

---

## 三、本数据集的能力边界（面试必答项）

| 能做 | 不能做 |
|---|---|
| 横截面相关性分析（合同/服务/费用 vs 流失） | 因果推断（未做实验、无对照） |
| 基于历史特征的流失风险排序 | 给出客户"真实离职概率"的保证 |
| 客户价值分层（基于费用与在网时长） | 标准 RFM（**无交易频次、无最近购买时间**） |
| 静态风险评分 | 时序趋势预测（**每个客户只有一个快照**） |
| 策略方向建议（假设性） | 宣称某策略已降低流失率（**无实验数据**） |

> 关于 RFM：本数据只有 `MonthlyCharges`（当前月费）与 `TotalCharges`（累计费用），
> **没有订单频次、没有最近一次消费时间**。因此只能构造"M（金额）+ 生命周期"的简化价值分层，
> 不得称为标准 RFM。这一点会在阶段四的客户分群分析与报告中明确标注。

---

## 四、建模宽表新增的 9 个派生字段

原始 21 列 + 9 个派生列 = `data/processed/churn_clean.csv` 的 **30 列**。
全部由 `src/data/data_cleaning.py` 的「步骤 4 / 5 / 9」生成，两次运行输出 SHA-256 一致。

| # | 新增字段 | 计算口径 | 用途与注意 |
|---|---|---|---|
| 1 | `SeniorCitizen_label` | `SeniorCitizen==1 → "Yes"`，否则 `"No"` | 只做报表可读，原 0/1 列保留供建模 |
| 2 | `ChurnFlag` | `Churn: Yes→1 / No→0` | 建模标签，**禁止入特征** |
| 3 | `IsNewCustomer` | `tenure == 0` | 标记当月新客，共 **11 人**（恰为 TotalCharges 缺失的那批） |
| 4 | `AvgMonthlyValue` | `tenure>0 ? TotalCharges/tenure : MonthlyCharges` | 历史平均月付费；新客用当前月费兜底，避免除零 |
| 5 | `ServiceCount` | 电话 + 多线路 + 6 项增值服务中取值为 `Yes` 的个数（0~8） | 服务广度；与流失**非线性**相关（0 项最高 43.8%，8 项最低 5.3%） |
| 6 | `HasInternet` | `InternetService != "No"` | 区分"无网络"客户，避免与"未购买增值服务"混淆 |
| 7 | `TenureBucket` | `pd.cut([-1,6,12,24,48,72])` → 0-6月 / 7-12月 / 13-24月 / 25-48月 / 49-72月 | 生命周期分析；`0-6月` 桶流失率 52.9% |
| 8 | `MonthlyBucket` | `pd.cut([0,35,70,90,120], right=False)` → 低档 / 中低档 / 中高档 / 高档 | 等宽分箱，边界不随样本漂移 |
| 9 | `ContractMonths` | Month-to-month=1 / One year=12 / Two year=24 | 把合同的"刚性"量化成月数 |

> 注意两个易混点：
> - **`TenureBucket` 的 0-6 月是闭区间**（含第 6 个月），所以它的 52.9% 与报告里"0–5 个月 54.3%"
>   是两种分箱，不是矛盾；报告用 6 个月等宽分箱（0–5 / 6–11 / …），应用图表用上表这 5 档。
> - `ServiceCount` 的口径含 `PhoneService` 与 `MultipleLines`，所以满值是 8 而不是 6。
