# 客户流失分析及预测系统（Customer Churn Analytics & Prediction）

> 基于 **Python + SQL(MySQL) + Power BI + Streamlit** 的电信客户流失端到端分析项目。
> 数据来源：IBM 官方公开数据集 *Telco Customer Churn*（真实、可追溯，非模拟数据）。

---

## 1. 项目要回答的业务问题

| 编号 | 业务问题 | 对应交付物 |
|---|---|---|
| Q1 | 客户整体流失情况如何？ | SQL 分析 / EDA 第 1 节 / BI 经营总览页 |
| Q2 | 哪些客户更容易流失？ | EDA 客户属性分析 / 流失分析页 |
| Q3 | 流失与哪些服务、合同、付款因素相关？ | SQL 分组流失率 / 相关性分析 |
| Q4 | 哪些客户具有较高商业价值？ | 客户分群（价值分层） |
| Q5 | 如何提前识别潜在流失客户？ | 机器学习模型（风险评分） |
| Q6 | 应采取什么挽留策略？ | 业务分析报告（阶段八） |

> 说明：数据集只包含「是否已流失」的历史标签，不含客户真实离职意愿、不含挽留实验结果。
> 因此模型输出是**基于历史特征的流失风险估计**，不等同于客户真实离职概率，也不代表挽留动作一定有效。

---

## 2. 目录结构

```
customer-churn-system/
├── data/
│   ├── raw/              # 原始数据（只读，永不覆盖）
│   ├── processed/        # 清洗后的分析宽表
│   └── external/         # 外部映射表（如地区码）
├── sql/                  # 建库建表、导入、业务分析 SQL
├── src/
│   ├── data/             # 数据加载、清洗、校验
│   ├── analysis/         # EDA、客户分群
│   ├── model/            # 特征工程、训练、评估
│   └── app/              # Streamlit 应用组件
├── notebooks/            # 探索性分析与建模 Notebook
├── scripts/              # 一次性执行的流水线脚本
├── reports/
│   ├── figures/          # 所有图表输出
│   └── docs/             # 数据字典、质量报告、分析报告、测试报告
├── dashboards/           # Power BI 文件与主题
├── models/               # 训练好的模型文件
├── tests/                # 自动化测试
├── logs/                 # 运行日志与检查结果
├── requirements.txt
├── PROJECT_PROGRESS.md   # 进度与验收台账（唯一可信的完成度依据）
└── README.md
```

---

## 3. 技术栈

| 技术 | 版本 | 用途 |
|---|---|---|
| Python | 3.11.5 | 主开发语言 |
| pandas / numpy | 2.2.3 / 1.26.4 | 数据清洗与计算 |
| matplotlib / seaborn | 3.9.2 / 0.13.2 | 静态可视化 |
| scikit-learn | 1.5.2 | 机器学习建模 |
| imbalanced-learn | 0.12.4 | 类别不平衡处理（仅训练集内） |
| MySQL | 8.x | 分析型数据库（4 张业务表 + SQL 分析） |
| SQLAlchemy + PyMySQL | 2.0.36 / 1.1.1 | Python ↔ MySQL 通道 |
| Streamlit | 1.40.1 | 交互式分析系统 |
| Power BI Desktop | — | 商业 BI 看板（正式交付物） |
| Git | 2.56.0 | 版本管理 |

---

## 4. 快速开始

```powershell
# 1. 进入项目
cd D:\项目制作\customer-churn-system

# 2. 激活虚拟环境
.\.venv\Scripts\Activate.ps1

# 3. 原始数据体检
python scripts\00_inspect_raw.py

# 4. 启动交互式系统（后续阶段）
streamlit run app.py
```

---

## 5. 数据来源与可追溯性

见 `docs/data_source.md`（含下载地址、获取日期、文件大小、SHA-256 校验值）。
原始文件存放于 `data/raw/Telco-Customer-Churn.csv`，**任何清洗脚本只读不写该文件**。

---

## 6. 当前进度

以 `PROJECT_PROGRESS.md` 为准。本项目坚持「跑通→验收→再下一阶段」，未实际运行验证的内容不会标记为完成。

---

## 7. 免责声明

- 本项目为个人求职作品集，业务场景（某电信企业）为**假设情境**，用于承载真实数据的分析框架。
- 报告中的策略建议属于**基于历史关联性的假设**，未经 A/B 实验验证，不宣称任何实际收益。
