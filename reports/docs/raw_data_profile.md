# 原始数据体检报告（阶段一）

- 生成时间：2026-12-18T11:36:46
- 数据文件：`data\raw\Telco-Customer-Churn.csv`
- 文件大小：970,457 字节
- SHA-256：`16320C9C1EC72448DB59AA0A26A0B95401046BEF5D02FD3AEB906448E3055E91`
- 数据规模：**7,043 行 × 21 列**

## 1. 完整性检查

| 检查项 | 结果 | 判定 |
|---|---|---|
| 行数 | 7,043 | 通过 |
| 列数 | 21 | 通过 |
| customerID 唯一 | True | 通过 |
| customerID 去重数 | 7,043 | 与行数一致 |
| 完全重复行 | 0 | 通过 |
| Churn 取值域 | ['No', 'Yes'] | 通过 |

## 2. 逐列画像

| 字段 | 唯一值数 | 空白字符串 | 可转数值 | 最小值 | 最大值 |
|---|---|---|---|---|---|
| customerID | 7043 | 0 | 否 |  |  |
| gender | 2 | 0 | 否 |  |  |
| SeniorCitizen | 2 | 0 | 是 | 0.00 | 1.00 |
| Partner | 2 | 0 | 否 |  |  |
| Dependents | 2 | 0 | 否 |  |  |
| tenure | 73 | 0 | 是 | 0.00 | 72.00 |
| PhoneService | 2 | 0 | 否 |  |  |
| MultipleLines | 3 | 0 | 否 |  |  |
| InternetService | 3 | 0 | 否 |  |  |
| OnlineSecurity | 3 | 0 | 否 |  |  |
| OnlineBackup | 3 | 0 | 否 |  |  |
| DeviceProtection | 3 | 0 | 否 |  |  |
| TechSupport | 3 | 0 | 否 |  |  |
| StreamingTV | 3 | 0 | 否 |  |  |
| StreamingMovies | 3 | 0 | 否 |  |  |
| Contract | 3 | 0 | 否 |  |  |
| PaperlessBilling | 2 | 0 | 否 |  |  |
| PaymentMethod | 4 | 0 | 否 |  |  |
| MonthlyCharges | 1585 | 0 | 是 | 18.25 | 118.75 |
| TotalCharges | 6531 | 11 | 是 | 18.80 | 8,684.80 |
| Churn | 2 | 0 | 否 |  |  |

## 3. 已发现的数据问题

1. **TotalCharges 存在 11 个空白字符串**，直接读取会被 pandas 判为 object 类型。
   - 这些行的 tenure 取值：[0]（若为 0，说明是「新入网当月」客户，非录入错误）
   - 其他非数值异常值：无
2. tenure=0 的客户数：11 人
3. TotalCharges 与 MonthlyCharges×tenure 的偏离：中位相对偏差 2.00%，超过 5% 的行数 1371。（全部业务字段为「当前值」，TotalCharges 为累计值，偏差可由历史资费变动解释，不直接清洗）
4. MonthlyCharges 取值范围：18.25 ~ 118.75

## 4. 阶段一结论

- 数据文件可完整读取，无解析报错，字段与 IBM 官方文档一致。
- 唯一硬伤是 TotalCharges 的空白字符串（对应 tenure=0 的新客户），留待阶段二统一处理。
- 无完全重复行、无重复客户编号，满足进入清洗阶段的条件。