# 数据来源说明（Data Provenance）

本项目的所有分析结论都建立在这份可追溯的公开数据集上。以下信息用于向面试官/评审者证明：**数据是真实的，不是编造的。**

---

## 1. 数据集身份

| 项目 | 内容 |
|---|---|
| 数据集名称 | Telco Customer Churn（电信客户流失） |
| 发布方 | IBM，作为 IBM Cognos Analytics / SPSS Modeler 的官方示例数据集 |
| 官方文档页 | https://www.ibm.com/docs/en/cognos-analytics/11.1.0?topic=samples-telco-customer-churn |
| 实际下载地址 | https://raw.githubusercontent.com/IBM/telco-customer-churn-on-icp4d/master/data/Telco-Customer-Churn.csv |
| 下载渠道性质 | IBM 官方 GitHub 组织仓库 `IBM/telco-customer-churn-on-icp4d`（与官方样例数据同源） |
| 获取日期 | 2026-12-18 |
| 文件大小 | 970,457 字节 |
| 文件行数（含表头） | 7,044 行 |
| 数据规模 | 7,043 条客户记录 × 21 个字段 |
| SHA-256 | `16320C9C1EC72448DB59AA0A26A0B95401046BEF5D02FD3AEB906448E3055E91` |
| 保存路径 | `data/raw/Telco-Customer-Churn.csv`（只读，任何脚本不得覆盖） |

## 2. 获取方式（可复现）

```powershell
# 项目根目录下执行
$url = "https://raw.githubusercontent.com/IBM/telco-customer-churn-on-icp4d/master/data/Telco-Customer-Churn.csv"
Invoke-WebRequest -Uri $url -OutFile "data\raw\Telco-Customer-Churn.csv" -UseBasicParsing
Get-FileHash "data\raw\Telco-Customer-Churn.csv" -Algorithm SHA256
```

校验值一致即证明拿到的是同一份文件。校验脚本：`scripts\00_inspect_raw.py`（每次运行都会重新计算 SHA-256 并写入报告）。

## 3. 数据性质与已知局限

1. **截面快照**：每个客户只有一条记录，代表某个时点的状态，没有时间序列，因此无法做趋势预测或生存分析。
2. **字段有限**：不含地区、年龄（仅老年的 0/1 标记）、客户满意度、竞品价格、营销触达记录等。
3. **类别不平衡**：流失客户 1,869 人（26.54%），非流失 5,174 人。
4. **无实验设计**：数据为观测数据，只能识别相关性，不能识别因果。
5. **数据年代**：IBM 样例数据未标注采集年份，费率水平（月费 18.25~118.75 美元）不代表当下市场行情，故本项目不做"金额折算/通胀调整"。

## 4. 使用声明

- 数据为公开样例数据，不含真实个人身份信息（customerID 为脱敏编码）。
- 本项目仅用于学习与求职作品展示，不做商业用途。
- 分析中所有"业务结论"均为基于该数据的统计推断，业务场景（某电信企业）为假设设定。
