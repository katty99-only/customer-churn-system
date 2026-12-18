# 客户流失分析及预测系统（Customer Churn Analytics & Prediction）

[![tests](https://img.shields.io/badge/pytest-60%20passed-brightgreen)](#9-怎么跑)
[![python](https://img.shields.io/badge/python-3.11-blue)](deploy/requirements-lock.txt)
[![license](https://img.shields.io/badge/data-IBM%20Telco%20(public)-lightgrey)](docs/metrics_dictionary.md)
[![demo](https://img.shields.io/badge/demo-2m58s%20video-orange)](docs/demo_video.md)

> 电信行业客户流失的端到端项目：**数据清洗 → MySQL 数仓与业务 SQL → EDA 与分群 → 机器学习风险评分 → Streamlit 交互系统 → Power BI 看板 → 分析报告**。
> 数据为 IBM 官方公开数据集 *Telco Customer Churn*（真实、可追溯），代码与结果全部可复现。
> 仓库：<https://github.com/katty99-only/customer-churn-system>　演示视频：`reports/demo/客户流失分析系统_演示视频.mp4`

---

## 1. 一句话结论

**26.54% 的客户已经流失，而流失集中在"月付合同 × 光纤 × 电子支票 × 入网不足半年"这群人身上；用 GradientBoosting 在测试集上做到 ROC-AUC 0.843、PR-AUC 0.660。**

**这套模型怎么变成钱**：测试集（1,409 人）里按阈值 0.369 触达 30%（452 人），能抓住 68.4% 的流失客户、71.4% 的流失月费，30% 挽留率下年化约 7.0 万；把同一阈值放到全量 7,043 人池，触达 2,150 人、命中 1,336 人（精确率 62.1%、覆盖 71.5%），期望挽回 36.0 万、投入 12.9 万、净 23.1 万（ROI 2.79）。

---

## 2. 项目亮点（面试可直接讲的三件事）

1. **不是"跑个模型"，而是做了一条能对账的数据链**：原始 CSV 指纹 → 清洗宽表（SHA-256 固定）→ MySQL 四表 + 宽视图 → BI 星型语义层 → 卡片数字，每一层的数字都能用 SQL 或测试复算出来。
2. **模型评估严谨**：8 组配置（4 算法 × 是否 SMOTE）各做 5 折交叉验证，按 **CV PR-AUC** 选型；测试集**只评估一次**；阈值不是 0.5 而是按业务成本在 CV 内选定（0.369）；同时给出混淆矩阵、提升十分位、SHAP 归因和 Top200 名单。
3. **有工程约束，不靠"我本地能跑"**：60 条自动化测试锁住数据口径与模型指标，一行命令即可回归；原始数据只读，预处理只在训练折内拟合，无信息泄漏。

---

## 3. 关键指标

| 维度 | 数值 |
| --- | --- |
| 样本量 | 7,043 客户 × 21 原始字段（清洗后 30 字段） |
| 整体流失率 | **26.54%**（1,869 人） |
| 月费池 / 流失客户月费池 | 456,116.60 / 139,130.85 |
| ARPU / 在网时长中位数 | 64.76 / 29 个月 |
| 最危险组合 | 月付合同 × 光纤：**54.61%** 流失 |
| 最安全组合 | 两年合同：**2.83%** 流失 |
| 模型 | GradientBoosting（阈值 0.369） |
| 测试集（1,409 人） | ROC-AUC **0.8432**、PR-AUC **0.6596**、精确率 0.566、召回率 0.685、F1 0.620 |
| 业务口径 | 触达 452 人（占测试集 32.1%）命中 256 人：客户召回 68.4%、流失月费捕获 71.4%；30% 挽留率下年化 **69,965** |
| 排序能力 | D1 十分位流失率 77.30%（2.91× 大盘），前 40% 覆盖 78.1% 流失客户 |
| SHAP Top5 | Contract_Month-to-month、tenure、OnlineSecurity_No、InternetService_Fiber optic、TechSupport_No |

---

## 4. 架构

![架构图](reports/figures/00_architecture.png)

五段流水线，每一段的产物都落盘：

| 阶段 | 主要产物 | 位置 |
| --- | --- | --- |
| ① 数据源 | 只读原始 CSV + SHA-256 基线 | `data/raw/`、`docs/data_source.md` |
| ② 数据加工 | 清洗宽表 7,043×30、11 张 EDA 图 + 7 张建模图、分群结果 | `data/processed/`、`reports/figures/` |
| ③ 数仓与分析 | MySQL 4 表 + `v_customer_360` + BI 星型层 + 24 条 SQL 结果 | `sql/`、`reports/sql_results/` |
| ④ 建模预测 | 选型对比表、模型文件、指标 JSON、提升表、Top200 名单 | `models/`、`reports/*.csv` |
| ⑤ 应用交付 | Streamlit 7 页、Power BI 4 页、PDF 报告 10 页、测试报告 | `src/app/`、`powerbi/`、`reports/` |

---

## 5. 目录结构

```
customer-churn-system/
├── data/               raw（只读）/ processed（清洗宽表）/ external
├── sql/                建库建表、导入、24 条业务分析、BI 星型视图
├── src/
│   ├── data/           加载与校验、清洗、入库
│   ├── analysis/       EDA、分群、绘图样式
│   ├── model/          特征定义、训练选型、评估与解释
│   ├── app/            Streamlit 应用（app / views / data）
│   └── report/         PDF 报告生成
├── notebooks/          探索性分析、建模复现
├── scripts/            流水线脚本（含架构图、冒烟测试、BI 语义层）
├── tests/              pytest：数据 / 模型 / 数据库 / 应用四层
├── reports/
│   ├── figures/        18 张分析图 + 架构图
│   ├── sql_results/    24 条 SQL 的落盘结果
│   └── docs/           数据质量、EDA、模型评估、SQL 分析、测试报告、指标口径字典
├── powerbi/            churn_dashboard.pbix、measures.dax
├── docs/               数据源、数据字典、环境、Power BI 构建手册
├── logs/               eda_facts.json 等运行留痕
├── PROJECT_PROGRESS.md 进度与验收台账（唯一可信完成度依据）
└── README.md
```

---

## 6. 如何运行

```powershell
cd D:\项目制作\customer-churn-system
$env:TMP="D:\churn_tmp"; $env:TEMP="D:\churn_tmp"   # 缓存不落 C 盘

# 0) 起数据库（便携版 MySQL 8.0，端口 3307）
powershell -File scripts\mysql_start.ps1

# 1) 数据体检 + 清洗（两次运行结果 SHA-256 一致）
.\.venv\Scripts\python.exe -m src.data.data_cleaning

# 2) 建库建表 + 导入 + 业务 SQL 分析
.\.venv\Scripts\python.exe -m src.data.init_database
.\.venv\Scripts\python.exe -m scripts.run_sql_analysis

# 3) 训练与评估（8 组配置 × 5 折 CV，输出指标与解释）
.\.venv\Scripts\python.exe -m src.model.train_model
.\.venv\Scripts\python.exe -m src.model.evaluate_model

# 4) 启动交互系统（默认 http://localhost:8501）
powershell -File scripts\start_app.ps1

# 5) 生成 PDF 报告
.\.venv\Scripts\python.exe -m src.report.build_report

# 6) 跑全量测试（60 条）
.\.venv\Scripts\python.exe -m pytest tests -q

# 7) 一条命令做完四关体检（数据指纹 → 测试 → 应用冒烟 → 产物），约 55 秒
.\.venv\Scripts\python.exe -m scripts.verify_all

# 8) 刷新指标口径字典（docs/metrics_dictionary.md，改了口径必须重跑，测试会校验一致性）
.\.venv\Scripts\python.exe -m scripts.build_metrics_dictionary
```

---

## 7. 交付物清单

| 交付物 | 路径 | 状态 |
| --- | --- | --- |
| 交互式分析系统（7 页） | `src/app/app.py` | ✅ 冒烟 8/8、pytest 60/60 |
| 统一视觉层（设计令牌 + 组件 + 全站样式） | `src/app/ui.py`、`.streamlit/config.toml` | ✅ 七页三视口 0 横向溢出、0 控制台错误 |
| UI 自动化回归与截图 | `scripts/ui_qa.py`、`scripts/ui_shot.py`、`reports/ui_preview/` | ✅ `python -m scripts.ui_qa` / `ui_shot` |
| PDF 分析报告（10 页，含预算—收益测算） | `reports/客户流失分析报告.pdf` | ✅ |
| MySQL 数仓 + 业务 SQL | `sql/`、`reports/sql_results/` | ✅ 24 条全跑通 |
| 模型与解释 | `models/`、`reports/figures/1*.png` | ✅ |
| 单客户 SHAP 归因（固定背景 + 按原始特征聚合） | `src/app/explain.py` | ✅ 同客户单独算与混批算差 0.0，可加性误差 3.5e-08 |
| Power BI 看板（4 页） | `powerbi/churn_dashboard.pbix`、`powerbi/churn_dashboard_4pages.pbit`、`reports/powerbi/` | ✅ 33 个视觉对象 / 25 个度量，pbix + pbit + PDF + 4 张 PNG |
| 自动化测试 | `tests/`、`reports/docs/test_report.md` | ✅ 60/60 |
| 一键回归体检（数据→测试→应用→产物） | `scripts/verify_all.py`、`reports/docs/verification_report.md` | ✅ 约 55 秒出结论，失败会写明原因 |
| 指标口径字典（全站唯一数字来源，脚本生成） | `docs/metrics_dictionary.md`、`scripts/build_metrics_dictionary.py` | ✅ `python -m scripts.build_metrics_dictionary --check` 校验一致性 |
| 运营名单导出（CSV + Excel 工作簿） | `src/app/exports.py`、`scripts/export_risk_list.py`、`reports/risk_list/` | ✅ 全量 7,043 人，含优先级/金额/动作/预算测算/口径说明 |
| 预算—收益测算器（边际收益定触达量） | `src/app/roi.py`、业务建议页第五节 | ✅ 可调预算/成本/挽留率，输出建议触达量与 ROI |
| 面试材料 | `docs/interview_qa.md`、`docs/resume_bullets.md`、`docs/demo_script.md` | ✅ |
| 演示视频（2 分 58 秒，含旁白） | `reports/demo/客户流失分析系统_演示视频.mp4`、`docs/demo_video.md` | ✅ `python -m scripts.build_demo_video` 可重出 |
| 可部署包（Docker / 云端 / 隧道） | `Dockerfile`、`docker-compose.yml`、`deploy/requirements-lock.txt`、`docs/deploy.md` | ✅ 本地与隧道已验证；Docker 文件齐全但本机无 Docker 未实跑 |

---

## 8. 技术栈

Python 3.11.5 · pandas 2.2.3 · scikit-learn 1.5.2 · imbalanced-learn 0.12.4 · SHAP 0.46 · MySQL 8.0.28 · SQLAlchemy 2.0.36 · Streamlit 1.40.1 · Plotly · matplotlib/seaborn · reportlab 4.2.5 · pytest 9.2.0 · Power BI Desktop 2.161 · Git

---

## 9. 边界与免责声明

- 数据集仅含"是否已流失"的历史标签，不含客户主观意愿与挽留实验结果；模型输出是**基于历史特征的流失风险估计**，不等同于真实离职概率。
- 业务收益（测试集口径年化 69,965 / 全量口径期望挽回 36.0 万）都是**假设 30% 挽留成功率**下的情景测算，不是实测收益，报告与问答中均按情景口径表述。
- 本项目为个人求职作品集，业务背景为假设情境，用于承载真实数据的分析框架。
- 详细口径与已知缺陷见 `PROJECT_PROGRESS.md` 与 `reports/docs/test_report.md`。
