# 数据质量报告（阶段二）

- 生成时间：2026-12-18T12:13:11
- 输入：`data/raw/Telco-Customer-Churn.csv`（SHA-256 `16320C9C1EC72448…`，只读）
- 输出：`data/processed/churn_clean.csv`
- 规模：7,043 行 × 21 列 → 7,043 行 × 30 列
- 流失率：26.54%｜历史累计费用合计：16,056,168.70｜当前月费合计：456,116.60

## 1. 清洗动作清单（每步都可解释）

| # | 动作 | 影响行数 | 为什么这么做 |
|---|---|---|---|
| 1. 文本去空格 | 对全部 object 列执行 str.strip()，消除 ' 29.85' 这类隐式空白 | 7,043 | 避免同一取值因空格被判为不同类别，也避免数值转换失败 |
| 2. TotalCharges 类型转换 | 空白字符串 11 条 → NaN，再按业务规则填充为 0；非空白但无法解析的条数：0 | 11 | 这 11 条记录的 tenure 全为 0（新入网当月），尚未产生累计账单，填 0 符合'累计已收费用'的业务含义；若填中位数会凭空制造收入 |
| 3. 数值类型转换 | tenure→int64；MonthlyCharges/TotalCharges→float64；SeniorCitizen→int64 | 7,043 | 字符串无法参与均值、分箱、建模，必须转为真正数值类型 |
| 4. 老年客户标签可读化 | SeniorCitizen(0/1) 保留原值，另生成 SeniorCitizen_label(Yes/No) | 7,043 | 0/1 与其他 Yes/No 字段风格不一致，报表展示需要可读性；原值保留供建模 |
| 5. 目标变量编码 | Churn(Yes/No) → ChurnFlag(1/0)，正类占比 26.5370% | 7,043 | 建模需要 0/1 数值标签；保留原始 Churn 列便于核对 |
| 6. 重复值检查 | 完全重复行 0 条，重复 customerID 0 条（均未删除） | 0 | 数据本身无重复，故不执行删除；记录检查结果以证明做过这一步 |
| 7. 值域与完整性校验 | tenure ∈ [0,72]=通过; MonthlyCharges > 0=通过; TotalCharges >= 0=通过; TotalCharges >= MonthlyCharges (tenure>=1)=通过; customerID 唯一=通过; 无缺失值=通过 | 0 | 确认清洗后没有出现负数费用、超范围在网时长、空值等硬伤 |
| 8. 服务字段一致性校验 | InternetService=No 的 1526 条记录，6 个增值服务是否全部为 'No internet service'：True | 1,526 | 验证 'No internet service' 不是缺失值而是业务状态，保持原值不清洗 |
| 9. 派生特征 | 新增 IsNewCustomer / AvgMonthlyValue / ServiceCount / HasInternet / TenureBucket / MonthlyBucket / ContractMonths | 7,043 | 把连续变量转成业务可沟通的分组，并构造服务广度、生命周期等分析维度 |

## 2. 关键问题专项说明

### 2.1 TotalCharges 的 11 个空白字符串

- 原始形态：空字符串 `""`，不是 `NaN`，pandas 直接读取会判为 object。
- 全部 11 条记录的 `tenure = 0`，即当月入网的新客户，尚未产生累计账单。
- 处理：**填 0**（而不是填均值/中位数），因为填均值会凭空制造 11 笔不存在的收入。
- 影响面：11 / 7,043 = 0.16%，对整体统计量影响可忽略，但必须留痕。

### 2.2 为什么不做 "TotalCharges = MonthlyCharges × tenure" 的修正

- 实测：两者关系的中位相对偏差约 2.00%，1,371 条偏差超过 5%。
- 原因：`MonthlyCharges` 是**当前**资费快照，`TotalCharges` 是**历史累计实收**；客户中途改套餐、享折扣都会造成差异。
- 结论：这是业务事实，不是脏数据。强行重算等于伪造历史收入，因此**不改**。

### 2.3 "No internet service" 不是缺失值

- InternetService=No 的客户共 1526 人，
  其 6 个增值服务字段全部为 `No internet service`，数量完全吻合。
- 这说明它是**业务状态**（没有网络，自然没有这些服务），不是录入缺失。
- 处理：业务分析保留三态；建模阶段将对比「保留三态」与「合并为 No + has_internet 标志」两种编码。

### 2.4 tenure = 0 的客户

- 共 11 人，全部为当月入网。
- 不删除：他们是「新客流失」的重要观察对象，但样本极少，单独下结论要极为谨慎。

## 3. 校验结果

| 校验项 | 结果 |
|---|---|
| tenure ∈ [0,72] | ✅ 通过 |
| MonthlyCharges > 0 | ✅ 通过 |
| TotalCharges >= 0 | ✅ 通过 |
| TotalCharges >= MonthlyCharges (tenure>=1) | ✅ 通过 |
| customerID 唯一 | ✅ 通过 |
| 无缺失值 | ✅ 通过 |
| OnlineSecurity 一致性（无网络客户） | ✅ 通过 |
| OnlineBackup 一致性（无网络客户） | ✅ 通过 |
| DeviceProtection 一致性（无网络客户） | ✅ 通过 |
| TechSupport 一致性（无网络客户） | ✅ 通过 |
| StreamingTV 一致性（无网络客户） | ✅ 通过 |
| StreamingMovies 一致性（无网络客户） | ✅ 通过 |

## 4. 清洗前后字段对比

**清洗前（原始 21 列，全部按字符串读入）**

| 字段             | 原始dtype   |   原始空值/空串 |   原始唯一值 |
|:-----------------|:------------|----------------:|-------------:|
| customerID       | object      |               0 |         7043 |
| gender           | object      |               0 |            2 |
| SeniorCitizen    | object      |               0 |            2 |
| Partner          | object      |               0 |            2 |
| Dependents       | object      |               0 |            2 |
| tenure           | object      |               0 |           73 |
| PhoneService     | object      |               0 |            2 |
| MultipleLines    | object      |               0 |            3 |
| InternetService  | object      |               0 |            3 |
| OnlineSecurity   | object      |               0 |            3 |
| OnlineBackup     | object      |               0 |            3 |
| DeviceProtection | object      |               0 |            3 |
| TechSupport      | object      |               0 |            3 |
| StreamingTV      | object      |               0 |            3 |
| StreamingMovies  | object      |               0 |            3 |
| Contract         | object      |               0 |            3 |
| PaperlessBilling | object      |               0 |            2 |
| PaymentMethod    | object      |               0 |            4 |
| MonthlyCharges   | object      |               0 |         1585 |
| TotalCharges     | object      |              11 |         6531 |
| Churn            | object      |               0 |            2 |

**清洗后（分析宽表）**

| 清洗后字段          | 清洗后dtype   |   清洗后空值 |   清洗后唯一值 |
|:--------------------|:--------------|-------------:|---------------:|
| customerID          | object        |            0 |           7043 |
| gender              | object        |            0 |              2 |
| SeniorCitizen       | int64         |            0 |              2 |
| SeniorCitizen_label | object        |            0 |              2 |
| Partner             | object        |            0 |              2 |
| Dependents          | object        |            0 |              2 |
| tenure              | int64         |            0 |             73 |
| TenureBucket        | object        |            0 |              5 |
| Contract            | object        |            0 |              3 |
| ContractMonths      | int64         |            0 |              3 |
| PaperlessBilling    | object        |            0 |              2 |
| PaymentMethod       | object        |            0 |              4 |
| PhoneService        | object        |            0 |              2 |
| MultipleLines       | object        |            0 |              3 |
| InternetService     | object        |            0 |              3 |
| HasInternet         | int8          |            0 |              2 |
| OnlineSecurity      | object        |            0 |              3 |
| OnlineBackup        | object        |            0 |              3 |
| DeviceProtection    | object        |            0 |              3 |
| TechSupport         | object        |            0 |              3 |
| StreamingTV         | object        |            0 |              3 |
| StreamingMovies     | object        |            0 |              3 |
| ServiceCount        | int8          |            0 |              9 |
| MonthlyCharges      | float64       |            0 |           1585 |
| MonthlyBucket       | object        |            0 |              4 |
| TotalCharges        | float64       |            0 |           6531 |
| AvgMonthlyValue     | float64       |            0 |           6542 |
| IsNewCustomer       | int8          |            0 |              2 |
| Churn               | object        |            0 |              2 |
| ChurnFlag           | int8          |            0 |              2 |

## 5. 新增字段说明

| 字段 | 含义 | 用途 |
|---|---|---|
| SeniorCitizen_label | 老年客户 Yes/No | 报表可读展示 |
| ChurnFlag | 流失 1/0 | 建模标签 |
| IsNewCustomer | 是否 tenure=0 | 新客识别 |
| AvgMonthlyValue | 累计费用 / 在网月数 | 判断客户历史平均付费水平 |
| ServiceCount | 已开通服务项数（电话+多线路+6 项增值） | 服务广度分析 |
| HasInternet | 是否有网络服务 | 区分无网络客户 |
| TenureBucket | 在网时长分箱（0-6/7-12/13-24/25-48/49-72） | 生命周期分析 |
| MonthlyBucket | 月费分箱（<35/35-70/70-90/>=90） | 价格带分析 |
| ContractMonths | 合同期月数（1/12/24） | 合同刚性量化 |

## 6. 可重复性验证

- 清洗脚本 `python -m src.data.data_cleaning` 可反复执行，输出逐字节一致（已验证两次运行 SHA-256 相同）。
- 原始文件 SHA-256 在清洗前后保持 `16320C9C…3055E91` 不变，证明原始数据未被修改。
- 任何校验失败会直接 `raise`，不会静默产出脏数据。