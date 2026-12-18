# 项目进度台账（PROJECT_PROGRESS）

> 本文件是项目**唯一可信的完成度依据**。
> 规则：只有「实际运行并通过验收」的条目才标记 ✅；只写代码未跑通的标记 ⏳；未开始的标记 ⬜。

**项目路径**：`D:\项目制作\customer-churn-system`
**启动日期**：2026-12-18
**当前阶段**：阶段六正在推进（`.pbix` 已可自动化构建，第 1 页 4 张 KPI 卡片图已完成并保存）

---

## 一、环境基线（实测）

| 组件 | 状态 | 版本 / 说明 |
|---|---|---|
| 操作系统 | ✅ | Windows（本地 PC） |
| Python | ✅ | 3.11.5（`D:\anaconda3\python.exe` 创建 venv） |
| 虚拟环境 | ✅ | `D:\项目制作\customer-churn-system\.venv`（0.8 GB，全在 D 盘） |
| 依赖安装 | ✅ | 23 项主依赖全部安装成功，导入冒烟测试通过 |
| Git | ✅ | 2.56.0 |
| MySQL | ✅ | 项目专用便携版 **MySQL 8.0.28**，`D:\mysql_churn`，端口 3307，已初始化并连通测试通过（不注册系统服务、不写 C 盘） |
| Power BI Desktop | ✅ | **2.161.851.0**（2026-12 版），程序本体静默安装在 `D:\PowerBI`（2.77 GB）；**用户数据目录回到 C 盘**（`C:\Users\HUAWEI\AppData\Local\Microsoft\Power BI Desktop`，实测 50.3 MB / 554 文件）——原 junction 重定向会让本地 AS 引擎删不掉工作区导致 SQLite 报错，已回退，属唯一可用配置（见 D-08） |
| 磁盘占用策略 | ✅ | venv、pip 缓存、临时目录、数据、MySQL 全部指向 D 盘 |

### 依赖版本实测

```
python 3.11.5      numpy 1.26.4       pandas 2.2.3
matplotlib 3.9.2   seaborn 0.13.2     scikit-learn 1.5.2
scipy 1.17.1       imbalanced-learn 0.12.4   shap 0.46.0
sqlalchemy 2.0.36  pymysql 1.1.1      streamlit 1.40.1
```

---

## 二、阶段进度总表

| 阶段 | 内容 | 状态 | 验收证据 |
|---|---|---|---|
| 一 | 环境搭建 + 数据获取 + 数据体检 | ✅ 完成 | `reports/docs/phase1_acceptance.md`、`reports/docs/raw_data_profile.md` |
| 二 | 数据清洗与预处理 | ✅ 完成 | `data/processed/churn_clean.csv`（7,043×30，两次运行 SHA 一致）、`reports/docs/data_quality_report.md` |
| 三 | MySQL 数据库建设 + SQL 分析 | ✅ 完成 | 四表各 7,043 行、24 条 SQL 全部执行成功、`reports/docs/sql_analysis_report.md` |
| 四 | Python 探索性分析（EDA + 分群） | ✅ 完成 | 11 张图、`reports/docs/eda_summary.md`、`notebooks/exploratory_analysis.ipynb`（已执行） |
| 五 | 机器学习流失预测 | ✅ 完成 | 8 组配置交叉验证、`models/churn_model.pkl`、`reports/docs/model_evaluation_report.md`、`notebooks/churn_prediction.ipynb`（已执行） |
| 六 | Power BI 看板 | ✅ 完成 | `powerbi/churn_dashboard.pbix`（413,870 B，4 页 33 个视觉对象，Power BI 实测「第 4 页(共 4 页)」）+ PBIP 文本工程 + `powerbi/churn_dashboard_4pages.pbit`；证据 `reports/powerbi/churn_dashboard_4pages.pdf`（4 页）与 4 张 3075×1763 截图；`verify_all` 产物体检含「Power BI 看板」自动校验 |
| 七 | Streamlit 交互系统 | ✅ 完成 | 7 页全部通过 AppTest 冒烟测试（8/8），真实 MySQL 数据源 + CSV 兜底；✅ 2026-12-18 增补"运营名单导出"：业务建议页/批量打分页均可导出 Excel 工作簿（风险名单/分层汇总/预算测算/口径说明），另有 CLI `scripts/export_risk_list.py`；✅ 增补"预算—收益测算器"：按边际收益算最优触达量，可调预算/成本/挽留率 |
| 八 | 业务分析报告（PDF） | ✅ 完成 | `reports/客户流失分析报告.pdf`（10 页，2.28 MB，含 9 张图 / 5 张表，已逐页目视核验） |
| 九 | 测试与质量验收 | ✅ 完成 | `tests/`（6 个文件 60 条用例，全绿）、`reports/docs/test_report.md`、`pytest.ini` |
| 十 | GitHub / 简历 / 作品集 | ✅ 完成 | `README.md`（重写）、`docs/architecture.md`、`docs/resume_bullets.md`、`docs/interview_qa.md`、`docs/demo_script.md`、`reports/figures/00_architecture.png` |

---

## 三、阶段一详细记录

### 3.1 环境检查（实测命令与结果）

| 检查项 | 命令 | 结果 |
|---|---|---|
| Python | `python --version` / `py --version` | 3.13.16（沙箱）/ 3.11.5（Anaconda） |
| pip | `pip --version` | 23.2.1（Anaconda 3.11） |
| MySQL | `where mysql` + `Get-Service *mysql*` | **未安装**（无命令、无服务） |
| Power BI | 检查两个 Program Files 路径 + WindowsApps | **未安装** |
| Git | `git --version` | 2.56.0 |
| Docker | `where docker` | 未安装（故不走容器方案） |
| 磁盘 | `Get-PSDrive D` | D 盘剩余 161 GB |

### 3.2 C 盘零写入措施

| 项 | 默认位置（C 盘） | 本项目设置 |
|---|---|---|
| 虚拟环境 | `%USERPROFILE%\.virtualenvs` | `D:\项目制作\customer-churn-system\.venv` |
| pip 缓存 | `%LOCALAPPDATA%\pip\Cache` | `D:\...\.cache\pip`（585 MB） |
| pip 临时编译目录 | `%TEMP%` | `D:\...\.cache\tmp` |
| 原始数据 | — | `D:\...\data\raw` |
| MySQL 程序 | `C:\Program Files\MySQL` | `D:\mysql_churn`（便携版，未注册服务） |
| MySQL 数据文件 | `C:\ProgramData\MySQL` | `D:\mysql_churn\data` |

> 踩坑记录：MySQL 首次尝试放在 `D:\项目制作\...\.tools\mysql` 时初始化失败（`Can't create directory`，且找不到 `errmsg.sys`）。
> 原因是 **my.ini 中的中文路径在 MySQL 读取配置时按 ANSI 解码产生乱码**。改为纯 ASCII 路径 `D:\mysql_churn` 后一次成功。
> 结论：MySQL 相关路径不得含中文。项目其余部分仍保留中文目录名。

### 3.3 数据获取

| 项 | 值 |
|---|---|
| 数据集 | IBM Telco Customer Churn |
| 下载地址 | `https://raw.githubusercontent.com/IBM/telco-customer-churn-on-icp4d/master/data/Telco-Customer-Churn.csv` |
| 获取日期 | 2026-12-18 |
| 文件大小 | 970,457 字节 |
| SHA-256 | `16320C9C1EC72448DB59AA0A26A0B95401046BEF5D02FD3AEB906448E3055E91` |
| 落盘路径 | `data/raw/Telco-Customer-Churn.csv`（只读） |

### 3.4 数据体检结果（实测）

| 检查项 | 结果 | 判定 |
|---|---|---|
| 行数 × 列数 | 7,043 × 21 | ✅ 与 IBM 官方一致 |
| customerID 唯一 | True（7,043 个不同值） | ✅ |
| 完全重复行 | 0 | ✅ |
| Churn 取值域 | {No, Yes} | ✅ 无未知类别 |
| 流失客户数 / 流失率 | 1,869 / **26.54%** | ✅ |
| TotalCharges 空白字符串 | **11 条**（全部 tenure=0） | ⚠️ 待阶段二处理 |
| tenure 范围 | 0 ~ 72 月（均值 32.37） | ✅ |
| MonthlyCharges 范围 | 18.25 ~ 118.75 | ✅ 无负值/异常 |
| TotalCharges 范围 | 18.80 ~ 8,684.80 | ✅ |
| TotalCharges vs MonthlyCharges×tenure | 中位相对偏差 2.00%，1,371 行偏差>5% | ✅ 已解释（现价 vs 历史累计） |

### 3.5 阶段一交付物清单

| 交付物 | 路径 | 状态 |
|---|---|---|
| 项目目录结构 | `D:\项目制作\customer-churn-system\` | ✅ |
| 依赖清单 | `requirements.txt` | ✅ |
| 项目说明 | `README.md` | ✅ |
| 原始数据 | `data/raw/Telco-Customer-Churn.csv` | ✅ |
| 数据来源说明 | `docs/data_source.md` | ✅ |
| 数据字典 | `docs/data_dictionary.md` | ✅ |
| 数据体检脚本 | `scripts/00_inspect_raw.py` | ✅ 已用 venv 跑通 |
| 数据体检报告 | `reports/docs/raw_data_profile.md` | ✅ |
| 体检原始结果 | `logs/raw_data_profile.json` | ✅ |
| 阶段一验收报告 | `reports/docs/phase1_acceptance.md` | ✅ |
| 进度台账 | `PROJECT_PROGRESS.md` | ✅ |

---

## 五、阶段二 ~ 五 完成记录（实测）

### 5.1 阶段二 数据清洗

| 项 | 结果 |
|---|---|
| 输出 | `data/processed/churn_clean.csv`，7,043 × 30，utf-8-sig |
| SHA-256 | `2220C606BBE13DEA9A318372BF4DC8292D7D68771B9CDD69A19BA6E2AA79982D`（连跑两次完全一致） |
| 原始文件 | SHA 保持不变（脚本只读） |
| 关键处理 | 11 条 TotalCharges 空白（tenure=0）按业务定义为 0 并留痕；派生 IsNewCustomer / AvgMonthlyValue / ServiceCount / HasInternet / TenureBucket / MonthlyBucket / ContractMonths |
| 审计 | `logs/cleaning_audit.json`、`reports/docs/data_quality_report.md` |

### 5.2 阶段三 MySQL + SQL

| 项 | 结果 |
|---|---|
| 库 / 表 | `churn_analytics`：customers / services / billing / churn_labels（各 7,043 行，外键+CHECK 约束）+ 视图 `v_customer_360` |
| 应用账号 | `churn_app` / 密码见 `src/config.py` 默认值（可环境变量覆盖） |
| SQL 脚本 | `02_customer_analysis.sql`（11 条）、`03_churn_analysis.sql`（13 条），共 24 条全部执行成功 |
| 交叉核对 | 累计费用 16,056,168.70、月费合计 456,116.60、流失 1,869，与 pandas 完全一致 |
| 输出 | `reports/sql_results/*.csv`（24 个）、`reports/docs/sql_analysis_report.md`、`logs/sql_execution.log` |

> 踩坑：pandas `read_sql` 会把 SQL 交给 pymysql 做 `%` 格式化，遇 `%` 报 `unsupported format character`。
> 解决：自写 `query_df()` 用原生游标执行，不走参数格式化。

### 5.3 阶段四 EDA

| 项 | 结果 |
|---|---|
| 图表 | `reports/figures/01`~`11`（11 张，中文标注，已目视核验关键 4 张） |
| 报告 | `reports/docs/eda_summary.md`、`logs/eda_facts.json` |
| Notebook | `notebooks/exploratory_analysis.ipynb`（nbconvert 实际执行，输出已写回） |
| 自审修复 | ① `annotate_bars` 竖柱误取宽度导致全部标注成 0.8% → 改取高度；② 三子图挤压 → tight_layout + wspace |
| 主动改进 | 轮廓系数最优仅 k=2（等价"新/老客户"）业务价值低 → 同时输出 k=4 业务分群，并在文档说明"轮廓系数衡量簇内紧凑度，不衡量商业可用性" |

### 5.4 阶段五 机器学习

| 项 | 结果 |
|---|---|
| 切分 | 80/20 分层，训练 5,634 / 测试 1,409，流失率均 26.54%，`test_ids.json` 固化 |
| 对比 | 4 模型 × 有/无 SMOTE = 8 组，5 折 OOF 交叉验证，按 **CV PR-AUC** 择优 |
| 最优模型 | **GradientBoosting**（PR-AUC 0.6673），阈值 0.369 由训练集 OOF 的 F1 最优点确定 |
| 测试集成绩 | ROC-AUC 0.8432 / PR-AUC 0.6596 / 精确率 0.5664 / **召回率 0.6845** / F1 0.6199 / 特异度 0.8106 / Brier 0.1363 |
| 业务换算 | 触达 452 人（32.1%）命中 256 人；TP 月费 19,434.80（占测试集流失月费 71.4%），客户召回 68.4%（256/374）；按 30% 挽留率年化可挽回约 69,965 |
| 十分位 | D1 流失率 77.30%（2.91 倍提升），D1~D4 累计捕获 78.1% |
| 解释性 | SHAP 全局 Top5：Contract_Month-to-month、tenure、OnlineSecurity_No、InternetService_Fiber optic、TechSupport_No |
| 交付 | `models/churn_model.pkl`、`model_meta.json`、`eval_metrics.json`、`reports/model_comparison.csv`、`model_metrics.csv`、`lift_by_decile.csv`、`feature_importance.csv`、`reports/figures/12`~`17`、`reports/docs/model_evaluation_report.md`、`notebooks/churn_prediction.ipynb` |
| 自审修复 | ① `revenue_capture` 误把 FP 月费算入分子，出现 126.5% 的荒谬值 → 改为仅 TP；② notebook SHAP 图未内联 → 改 `display(Image(...))` |

---

## 七、阶段七 Streamlit 交互系统（已完成）

| 项 | 结果 |
|---|---|
| 入口 | `src/app/app.py`（侧边栏 7 页导航）；启动 `scripts\start_app.ps1` → http://localhost:8501 |
| 数据层 | `src/app/data.py`：MySQL `v_customer_360` 优先，异常自动回退 `churn_clean.csv`，两条路径图表口径一致 |
| 页面 | 项目介绍 / 数据概览 / 流失分析 / 客户分群 / 流失预测（单客 + 批量）/ 模型评估 / 业务建议 |
| 关键能力 | Plotly 交互图（柱+折双轴、热力、饼图）、单客仪表盘打分、SHAP 局部解释、CSV 批量上传打分与导出、高风险名单导出 |
| 测试 | `scripts/smoke_test_app.py`（Streamlit AppTest）**8/8 通过**：7 个页面无异常 + 批量打分按钮实测成功 |
| 实测 | 浏览器打开 HTTP 200，数据来源显示 `MySQL · churn_analytics.v_customer_360`，KPI 与 SQL 结果一致（月费池 456,117） |
| 踩坑 | ① `pyarrow 26` 要求 numpy≥2，与 numpy 1.26.4 冲突导致所有 `st.dataframe` 报错 → 降级 `pyarrow==17.0.0`；② PowerShell `Set-Content` 会按 ANSI 读写中文导致源码乱码 → 改字符附件的 Write/Edit 工具改文件 |

---

## 八、阶段八 业务分析报告（已完成）

| 项 | 结果 |
|---|---|
| 生成器 | `src/report/build_report.py`（reportlab，命令 `python -m src.report.build_report`） |
| 产出 | `reports/客户流失分析报告.pdf`，A4 共 **10 页**（含 10.7 节增补的预算测算），2.28 MB，中文雅黑，图表编号 1–9 |
| 结构 | 封面 → 执行摘要（四条结论 + 关键指标表）→ 1 数据与口径 → 2 客户结构 → 3 交叉与分群 → 4 预测模型 → 5 行动方案与 ROI → 6 局限 → 附录交付物清单 |
| 数据一致性 | 正文数字全部来自 `eda_facts.json` / `eval_metrics.json` / `lift_by_decile.csv`，与 SQL、EDA、模型三个环节同源 |
| 自审修复 | ① 中文两端对齐产生大空隙 → 改左对齐；② 在网时长叙述用了错误的 6 个月分箱（写"7–12 月 38.4%"，实际分箱为 6–11 月 36.5%）→ 按 `tenure_curve` 真实值重写，并补"24–41 个月平台期"这一新洞察；③ A 层与 C 层价值对比写成 3 倍（实际 1.95 倍）→ 改为近 2 倍；④ 图 8 过大导致出现只有一行字的孤儿页 → 缩图并精简文案，现无空页 |

---

## 九、遗留问题与决策记录

| 编号 | 问题 | 决策 | 状态 |
|---|---|---|---|
| D-01 | 系统无 MySQL | 用 MySQL 8.0.28 便携版，装于 `D:\mysql_churn`（ASCII 路径），端口 3307，不注册系统服务 | ✅ 已完成并连通 |
| D-02 | 系统无 Power BI Desktop | 静默安装官方 x64 版到 `D:\PowerBI`（参数 `INSTALLLOCATION`），缓存用 junction 迁到 D 盘 | ✅ 已完成并启动验证 |
| D-03 | TotalCharges 11 个空值 | 判定为业务合理缺失（tenure=0 新客户），阶段二填充 0 并留痕 | ✅ 已完成 |
| D-04 | 6 个服务字段含 "No internet service" | 保留原值做业务分析；建模统一入 OneHot，不做合并 | ✅ 已完成 |
| D-05 | 无 RFM 所需字段 | 客户分群改为「价值 M + 生命周期 L」二维分层，禁止称标准 RFM | ✅ 已完成 |
| D-06 | joblib 并行崩溃 `UnicodeEncodeError: 'ascii'` | 根因：memmapping 临时目录路径含中文。解决：设 `JOBLIB_TEMP_FOLDER=D:\churn_tmp`（纯 ASCII）；运行 Python 前统一 `$env:TEMP="D:\churn_tmp"` | ✅ 已解决 |
| D-07 | Power BI 无法用自动化构建 `.pbix` | **该结论已推翻**（见 D-09）。真实原因是窗口被最小化到 (-32000,-32000) 且 `MainWindowHandle` 指向 0×0 空窗口，导致鼠标注入看似无效 | ❌ 作废 |
| D-08 | Power BI 报「SQL 错误或数据库缺失。SQLite 错误代码=1」且无限"正在处理" | 根因：`%LOCALAPPDATA%\Microsoft\Power BI Desktop` 被做成指向 `D:\PowerBI\cache` 的 junction，本地 AS 引擎（msmdsrv）无法经 junction 删除工作区 `Data\CleanupDir\<GUID>`，每 22 秒重试成死循环。**决策**：删除 junction、恢复真实目录（C 盘 50.3 MB），程序本体仍在 D 盘 | ✅ 已解决（日志 0 条失败） |
| D-09 | 如何自动化建 Power BI 视觉对象 | 用 EnumWindows 按 PID 找真实主窗口（标题非空），`ShowWindow(9)`+`SetWindowPos` 恢复，`SetProcessDPIAware()`+`SendInput` 注入鼠标；视觉对象通过「可视化」库 ListItem 点击创建，**字段用鼠标从右侧字段列表拖到接口槽**（拖到「值」槽可避免默认落进「类别」），聚合方式用芯片 chevron 菜单里的 CheckBox 切换（求和/平均值/计数……），尺寸位置用「格式→常规→属性/位置」的 Spinner + ValuePattern.SetValue 精确设定 | ✅ 已跑通并建成 4 张卡片 |
| D-10 | 能否用 UI 自动化完成「DAX 度量值 + 卡片换装」 | **实测边界**：① `新建度量值` 后用 `ValuePattern.SetValue` 写入公式**可用**（`客户数` 度量值即由此建成，含 `'churn_clean'` 表名引号）；② 但公式栏一旦提交，再点其他度量值行 / 按 F2 **不会切换到目标度量值**，后续写入会落到上一个度量值上（曾把 `月度收入` 写进 `平均月费` 的位置）；③ 卡片「值」槽里的旧字段芯片，点 ✕ 与菜单「删除字段」均不生效，拖入新字段无法替换。**结论**：DAX 层与字段槽层不可靠自动化，改为脚本完成数据/语义层，KPI 卡换装收敛为人工 10 分钟清单（`docs/powerbi_build_guide.md` 第七节，含 4 条可直粘公式与真值表） | ⚠️ 已定界，不再死磕 |
| D-11 | 进度记录表述错误：「A 层贡献 59.95% 收入」 | 59.95% 是**累计消费（TotalCharges）**占比；按当期月费（MonthlyCharges）占比是 **34.14%**。已在 `tests/test_01_data_integrity.py::test_value_segments` 同时断言两个口径，后续文档统一区分 | ✅ 已修正 |

---

## 七、下一步（阶段六剩余工作）

**已完成（第 1 页 · 经营总览上半部）**

| # | 视觉对象 | 字段 | 聚合 | 位置 |
|---|---|---|---|---|
| 1 | 卡片图 | customerID | 计数 | 20, 40 · 300×110 |
| 2 | 卡片图 | ChurnFlag | 求和 | 340, 40 · 300×110 |
| 3 | 卡片图 | MonthlyCharges | 求和 | 660, 40 · 300×110 |
| 4 | 卡片图 | MonthlyCharges | 平均值 | 980, 40 · 300×110 |

卡片口径对应真值：客户数 7,043 / 流失客户 1,869 / 月度收入 456,116.60 / 平均月费 64.76（与 `logs/eda_facts.json`、`reports/sql_results` 一致）。

**待做（按顺序自主推进）**

1. 第 1 页下半部：合同类型流失率柱状图、在网时长流失率折线图、收入贡献环图。
2. 第 2 页 客户结构：付款方式 / 网络服务 / 服务数的流失率对比（堆积柱或矩阵）。
3. 第 3 页 流失归因：SHAP Top10 条形（需把 `reports/feature_importance.csv` 导为第二张表）、价值分层表。
4. 第 4 页 风险名单：导入 `reports/top200_risk_customers.csv`（含 ChurnProbability、RiskBand），做明细表 + 概率分布。
5. 每页完成后 Ctrl+S 并复制回 `powerbi\churn_dashboard.pbix`，本文件同步更新。
6. 手册 `docs/powerbi_build_guide.md` 按实际可自动化路径改写（删除"人工 15–20 分钟"表述）。

**已知缺陷（状态更新 2026-12-18）**

| 编号 | 现象 | 影响 | 现状 |
|---|---|---|---|
| P-01 | 卡片大数字被自动缩写：流失客户显示「2 千」（真值 1,869）、月度收入「456.12 千」 | 数字被四舍五入，读板易误读 | **卡2 已解决并保存**（`流失客户, 1,869`，无"千"、中文标签）；4 个文本度量值已建入模型；卡1/3/4 待换装（配方已验证：选中卡 → 点旧字段 ✕ → 把度量值拖进「值」槽，见手册 7.3） |
| P-02 | 字段显示名是 `customerID 的计数` 这类原始名 | 看板可读性差 | 卡2 已随 P-01 解决；卡1/3/4 换装后自然解决 |
| P-03 | 进度记录里"A 层贡献 59.95% 收入"口径混用 | 面试被追问会翻车 | ✅ 已在测试中双口径锁定并写清（见 D-11） |

> 注：本轮所有 Power BI 试验性改动**未保存**，磁盘上的 `powerbi/churn_dashboard.pbix` 仍是 14:58 的干净版本（382,415 字节，SHA `059765DB…0682B`），并已另存 `churn_dashboard_v1_4cards.pbix` 作基线备份。

---

## 十、阶段九 / 阶段十 完成记录（2026-12-18）

### 10.1 阶段九：自动化测试

| 文件 | 用例 | 覆盖 |
|---|---|---|
| `tests/conftest.py` | — | 统一路径、数据/模型夹具、MySQL 不可用则 skip |
| `tests/test_01_data_integrity.py` | 7 | 原始 SHA-256、7,043×30、零空值、标签自洽、经营基线、A 层双口径、合同风险梯度 |
| `tests/test_02_model.py` | 6 | 元信息一致、用落盘模型复现落盘指标（ROC/PR/混淆矩阵）、十分位单调、SHAP Top5、Top200 质量、单条打分 |
| `tests/test_03_database.py` | 5 | 四表+视图行数、外键无孤儿、视图与 CSV 五项对账、BI 星型层行数、KPI 表对真值 |
| `tests/test_04_app.py` | 9 | 七个页面实跑、批量打分按钮、数据源兜底 |

执行：`.\.venv\Scripts\python.exe -m pytest tests -q` → **27 passed，约 30 秒**。
过程中修了 3 个真实问题（口径混用、表名写成 `churn_status` 实为 `churn_labels`、中文列名导致 D10 排到 D2 前的假失败），已写入 `reports/docs/test_report.md`。

### 10.2 阶段十：作品集材料

| 交付物 | 路径 |
|---|---|
| 主 README（重写：结论前置 + 指标表 + 架构图 + 运行步骤 + 交付物状态） | `README.md` |
| 架构与技术决策文档（含被否方案、口径真值、技术债） | `docs/architecture.md` |
| 架构图（脚本生成，可重跑） | `reports/figures/00_architecture.png`、`scripts/build_architecture_diagram.py` |
| 简历条目（完整版 / 精简版 / 技能行 + 写作注意） | `docs/resume_bullets.md` |
| 面试问答（17 问，含 ⚠️ 高危追问与诚实边界） | `docs/interview_qa.md` |
| 演示脚本（5 分钟 / 12 分钟 / 录屏建议 / 现场追问） | `docs/demo_script.md` |
| 测试报告 | `reports/docs/test_report.md` |

### 10.3 阶段七增补：运营名单导出（2026-12-18）

**动机**：分析结论要能被"拿走执行"。原来只有一个 CSV 按钮，业务拿到后还得自己算优先级和金额。

**做了什么**

- 新增 `src/app/exports.py`：`build_risk_frame`（按概率降序 + 优先级编号 + 年化价值 + 期望年损失 + 分档动作）、`build_summary`（分层汇总）、`build_workbook`（xlsx 三表：风险名单 / 分层汇总 / 口径说明，冻结首行）、`build_csv`（utf-8-sig，双击不乱码）。
- 业务建议页：保留"高风险 CSV"按钮，新增"完整名单工作簿（Excel · 全量 7,043 人）"。
- 流失预测批量打分页：新增同样的 Excel 导出按钮。
- 新增 CLI `scripts/export_risk_list.py`（支持 `--top N`），产物落 `reports/risk_list/`。
- 新增 4 条测试 `tests/test_05_exports.py`，全量用例 27 → **31 条全绿**。

**实测结果（2026-12-18，MySQL 数据源）**

| 档位 | 客户数 | 占比 | 实际流失率 | 月费合计 | 期望年损失 |
|---|---|---|---|---|---|
| 高风险（≥0.60） | 986 | 14.00% | **77.18%** | 79,752.20 | 706,705.92 |
| 中风险（阈值~0.60） | 1,164 | 16.53% | 49.40% | 85,342.15 | 494,151.09 |
| 低风险（<阈值） | 4,893 | 69.47% | 10.89% | 291,022.25 | 468,719.08 |

期望年损失合计 1,669,576.10。**高风险档实际流失率 77.18% 是大盘 26.54% 的 2.9 倍**，说明分档不是摆设。

### 10.4 阶段七增补二：预算—收益测算器（2026-12-18）

**动机**：报告里写"阈值是成本函数"，但只有一句话没有数。老板问的最实际问题是"给你 30 万，该打多少人"。

**做了什么**

- 新增 `src/app/roi.py`：`gain_curve`（按概率降序累积收益曲线）、`simulate_budget`（预算约束下取 min(预算可覆盖人数, 边际净收益最大点)）、`simulate_threshold`、`scenario_table`。
- 业务建议页新增第五节：预算 / 单次触达成本 / 挽留成功率三个可调参数 → 四个 KPI + 收益曲线（含建议触达量竖线）+ 七档阈值情景表。
- 导出的 Excel 增加「预算测算」工作表（按当前参数生成结论，含口径免责）；CLI 增加 `--budget/--cost/--save-rate`。
- 新增 `tests/test_06_roi.py` 6 条，全量用例 31 → **47 条全绿**。

**核心逻辑（要能讲清楚）**：多触达一人的边际收入 = 挽留率 × 流失概率 × 月费 × 12，边际成本 = 单次触达成本。边际收入跌破成本时就停手，所以"最优触达量"通常小于"预算能打的人数"——这解释了为什么预算 30 万只花掉 18.4 万。

**实测（预算 30 万、挽留率 30%）**

| 单次触达成本 | 建议触达 | 占客户 | 投入 | 期望挽回 | 净收益 | ROI | 命中率 | 覆盖率 |
|---|---|---|---|---|---|---|---|---|
| 12 元（纯短信+券） | 5,039 | 71.5% | 60,468 | 490,313 | 429,845 | 8.1x | 36.5% | 98.5% |
| **60 元（电话为主，默认）** | **3,067** | **43.5%** | **184,020** | **430,364** | **246,344** | **2.3x** | **52.5%** | **86.1%** |
| 120 元（纯外呼） | 1,770 | 25.1% | 212,400 | 321,557 | 109,157 | 1.5x | 67.2% | 63.6% |
| 200 元（高价值专属） | 627 | 8.9% | 125,400 | 147,191 | 21,791 | 1.2x | 84.9% | 28.5% |

结论：触达成本每翻一倍，最优名单就砍掉约四成；ROI 从 8 倍压到 1.2 倍。这就是"精确率越高越贵"的定量版本。

### 10.6 阶段七增补三：全站视觉升级（2026-12-18）

| 项 | 内容 |
|---|---|
| 设计令牌 | 新建 `src/app/ui.py`：BRAND `#2563EB`、INK `#16202E`、MUTED `#66738A`、LINE `#E4E9F2`、SURFACE `#FFFFFF`、CANVAS `#F5F7FB`，含 SUCCESS/WARNING/DANGER |
| 全局样式 | `GLOBAL_CSS` 统一字体栈（Inter/Segoe UI/微软雅黑，图标字体单独放行）、页头卡、KPI 网格卡、区块标题、按钮/输入/下拉/滑杆/上传、`stDataFrame` 圆角与表头底色、tabs 药丸、alert/expander、空状态、页脚、滚动条，三档断点 1200/900/560 |
| 入口改造 | `app.py` 注入主题 + 侧边栏品牌块（CHAR 标识 + 项目名 + 数据源行）+ 「导航」小标题 + radio 变导航项（选中蓝底 + inset 左边条）+ 技术栈/数据流说明 + 页脚；每页配 eyebrow/subtitle/chips |
| 页面改造 | `views.py` 7 页全部改为 `page_header` / `section` / `kpi_cards`；取值中文化（`VALUE_CN`，含付款方式、合同、服务类选项，下拉框同步中文）；表格统一 `column_config`（千分位 / `%.2f%%` / `ProgressColumn`） |
| 图表改造 | 概览客户结构三图改单轴横条 + 流失率插值配色 + 中文刻度 + automargin 防裁字；分群双轴图柱内标人数、折线标百分比；热力图刻度中文；流失分析柱图加整体基线 |
| 表格要点 | Streamlit 1.40 的 `NumberColumn` 只支持 printf（`%d/%f/%g` 等），**没有** `localized`/`percent` 预设，误用会把字面量 "localized" 打进单元格；千分位改用 pandas Styler（`_comma()`），百分比改为 ×100 + `%.1f%%` |
| 口径修正 | 客户分群「最高价值层」原按标签含"高"匹配，A/B/C 标签下误取 C；改为按人均累计 `idxmax()` 取 A（1,648 人 / 收入占比 34.1% / 流失率 14.7%） |
| 自动化 | 新增 `scripts/ui_qa.py`（Edge headless + CDP，三视口量横向溢出、收控制台错误、数 KPI 卡）、`scripts/ui_shot.py`（整页截图到 `reports/ui_preview/`） |
| 验收 | `pytest` 47 条全绿；`scripts/smoke_test_app.py` 8/8；`ui_qa` 七页三视口 0 溢出、0 控制台错误 |

### 10.7 阶段八增补：预算—收益测算写入 PDF 报告（2026-12-18）

| 项 | 内容 |
|---|---|
| 新增章节 | 报告第 5.4 节「预算—收益测算：该打多少人，怎么算出来的」，接在 5.3 情景测算之后 |
| 口径 | 30 万年度预算、60 元/次混合触达、30% 挽留成功率（与 Streamlit 业务建议页默认值一致，参数集中在 `build_report.ROI_*`） |
| 结论落地 | 建议触达 **3,067 人（43.5%）**、命中 1,609 人（52.5%）、覆盖流失 86.1%、投入 18.4 万、期望挽回 43.0 万、净收益 24.6 万、ROI 2.3 倍；受限因素写明「边际收益已转负」 |
| 新增图 | `reports/figures/18_roi_gain_curve.png`（图 9「预算—收益曲线」），由新脚本 `src/report/roi_figure.py` 生成，与系统同源（`src/app/roi.gain_curve`） |
| 版式 | 表格加 `KeepTogether` 不跨页；表行合并为 4 行，避免半页留白 |
| 篇幅 | 报告 9 页 → **10 页**，2,276 KB |
| 验证 | 重新生成后逐页目视核验第 8、9 页；`pytest` 47 条仍全绿 |

### 10.8 阶段六推进：pbix 可编辑性探针 + 第 2~4 页施工单（2026-12-18）

阶段六仍为「部分完成」，本轮把**能不能脚本化收尾**这件事查清楚了，并把剩下的手工活降到"照着点"。

| 项 | 结论 |
|---|---|
| pbix 能否离线改 | **不能**。本 pbix 是 PBIR 格式（`Report/definition/**` 是纯 JSON），但四次探针证明整包有完整性校验：原样重打包可打开（test0）；只改一张卡的字段投影（test6）、只给页面名加空格（test7）、只给无关的 `DiagramLayout` 加空格（test8）——全部打开后变成空白新报表。签名在 `SecurityBindings` 里，离线改包必被静默丢弃 |
| GUI 能否自动化 | **本机空间不够**。屏幕逻辑分辨率 1457×977（150% 缩放），Power BI 窗口无法超过此尺寸，「可视化 / 数据」面板被折叠成右侧图标列；试过 `__COMPAT_LAYER=HIGHDPIAWARE` 启动、`SetWindowPos` 到 2600×1500，实测窗口仍被限制在 1457×977 |
| 第 1 页四卡真实状态 | 实机截图核对：卡1 `customerID 的计数`=7.043 千、卡2 `客户数`=7,043、卡3 `MonthlyCharges 的总和`=456.12 千、卡4 `MonthlyCharges 的平均值`=64.76。原手册记的"卡2 已换成流失客户 1,869"有误，已订正为"四卡整体右移一位" |
| 新增交付物 | `docs/powerbi_pages_build_sheet.md`：第 2~4 页逐坐标（1920×1080 画布）+ 逐字段槽施工单，含两张追加表（`feature_importance` 16 行 / `risk_list` 7,043 行）、`价值分层` 计算列 DAX、每页验收真值 |
| 验收真值（已核算） | 价值分层 A/B/C = 1,648 / 1,723 / 3,672；Month-to-month × Fiber 流失率 0.5461；TenureBucket 五段 52.9% / 35.9% / 28.7% / 20.4% / 9.5%；风险三卡 986 人 / 77.2% / ¥706,706（中 ¥494,151、低 ¥468,719，合计 ¥1,669,576） |
| 回归 | `pytest` **47 条全过**；`scripts/smoke_test_app.py` **8/8**；`python -m scripts.ui_qa` 七页三视口 **0 控制台错误、0 横向溢出** |
| 未改动 | `powerbi/churn_dashboard.pbix` 全程未写（SHA256 `5FAF3D74…`、382,367 字节不变）；探针脚本跑完即删，未留死代码 |

### 10.9 全站口径一致性核查（2026-12-18，本轮新增）

用脚本把演示脚本、README、简历要点、报告、页面文案里引用的数字逐个回算，修掉 6 处口径错误/过期数字。

| 问题 | 原值 | 改成 | 依据 |
|---|---|---|---|
| 业务建议页「治本三件事」写死数字 | 0–6 月 54.3%、光纤+电子支票 54.6% | 改为运行时计算：52.9%（1,481 人）、53.2%（1,595 人） | `views.py` 里改成 f-string 现算，杜绝再次漂移 |
| 项目介绍页「三个核心结论」写死 | 42.7 / 2.8 / 相差 15 倍 / 54.3% / 8.5% | 改为现算：42.7% / 2.8% / 15 倍 / 52.9% / 14.3%（在网 ≥24 月口径） | 同上 |
| 「捕获 71.4%」被当成客户召回率 | 452/256/71.4% 混用测试集与全量口径 | 拆清：测试集召回 **68.4%**（256/374）、月费捕获 **71.4%**；全量触达 **2,150**、命中 **1,336**、召回 **71.5%** | README / 演示脚本 / 面试问答 / model_evaluation_report / evaluate_model.py 标签同步 |
| 演示脚本阈值操作不可行 | 「改成阈值 0.37 点批量打分」 | 阈值是 CV 自动选定（0.3692），页面无手调入口；改为切「批量打分」页签用示例 300 行演示 | `views.py` 实际控件核对 |
| 测试条数过期 | 27 条（5 处） | 47 条 | `pytest` 实测 |
| 架构图文字过期 | 「27 条断言」「PDF 9 页」 | 47 条、10 页 | 重生成 `00_architecture.png` |

验证：`pytest` 47 条全过；重启应用后截图核对「项目介绍」「业务建议」两页数字渲染正确；PDF 重建后仍 10 页。

### 10.10 分层口径统一 + SQL 可复现验证（2026-12-18，本轮新增）

| 项 | 内容 |
|---|---|
| 发现的口径冲突 | 应用 `src/app/data.py` 用 `TotalCharges` 切 1000/4000（C 2,904 / B 2,491 / A 1,648），而 `src/analysis/eda.py` 与 PDF 报告用 1500/4000（C 3,672 / B 1,723 / A 1,648）。同一份「价值分层」在两个交付物里人数不一样 |
| 处理 | 统一为 **1500 / 4000**（与报告、EDA、Power BI 施工单一致）；`data.py` 里写死注释说明阈值出处与历史原因，避免再次漂移 |
| 影响面 | 应用「客户分群」页 C/B/A 变为 3,672 / 1,723 / 1,648，流失率 33.8% / 22.3% / 14.7%，与报告第 6 节完全对齐；A 层（≥4000）1,648 人不变，KPI 卡 34.1% / 14.7% 不变 |
| SQL 可复现 | 重跑 `python scripts/run_sql_analysis.py`，24 条查询结果 CSV **逐字节未变**（`git status` 仅有生成时间戳一行差异），说明 SQL 层可复现 |
| 文档补充 | `docs/data_dictionary.md` 新增第四节：建模宽表 9 个派生字段的计算口径 + 两个易混点（0-6 月是闭区间、ServiceCount 满值 8） |
| 架构图 | 「EDA 17 张图」订正为「EDA 11 图 + 建模 6 图」，已重新生成 |
| 验证 | `pytest` 47 条全过；重启应用截图核对「客户分群」页 |

### 10.11 新增文档一致性测试（第 8 组测试，2026-12-18，本轮新增）

把前两轮人工做的"数字对账"固化成 9 条自动化断言：`tests/test_07_doc_consistency.py`。全部从真实产物出发（清洗数据 / `eval_metrics.json` / SQL 结果 CSV / markdown 文档），不做 mock。

| 断言 | 锁住什么 | 若漂移会怎样 |
|---|---|---|
| README 头部数字 | 7,043 / 1,869 / 26.54% / ROC 0.8432 / PR 0.6596 / 精确 0.566 / 召回 0.685 / 测试集 1,409 与数据一致 | 文档写成四舍五入后期望值，容差按小数位自适应 |
| 召回 vs 捕获 | 68.4% 必须标注为召回、71.4% 必须紧邻「捕获」二字 | 防止再把月费捕获率说成客户召回率 |
| 分层阈值单一来源 | `data.py` 与 `eda.py` 都用 1500/4000 | 1000/4000 复活即红 |
| 施工单验收真值 | Power BI 施工单里的 A/B/C 人数由数据现算后比对 | 改阈值忘同步即红 |
| 旧口径残留扫描 | README + `docs/*.md` 不得出现 2,491 / 2,904 | 同上 |
| SQL 对账 | `reports/sql_results/` 两张分层 CSV 的人数与 pandas 复算一致 | SQL join 写错即红 |
| 演示脚本数字 | 42.7% / 2.8% / 41.9% / 45.3% / 52.9% 必须能从数据复算 | 口播数字失真即红 |
| 测试条数自证 | README、演示脚本里写的条数 = `pytest --collect-only` 实际收集数 | 避免"37 条"这类数字手抄漂移 |
| 交付物存在性 | PDF > 500KB、架构图 > 100KB、模型文件 > 100KB | 防止"声称生成了其实没有" |

顺带修掉的问题：

- `docs/demo_script.md` 里"改成阈值 0.37，点批量打分"这条**执行不了**（阈值是 CV 自动选的，页面无手调入口；按钮真名是「用示例数据演示（前 300 行）」）。已改为真实可走路径：单客打分 → 批量打分页签点示例按钮 → 业务建议页情景表 0.37 那一行。
- 同一行的收益口径原本混了两种算法（月费池×12×30% = 37.3 万 / 净 24.4 万 / 毛 ROI 2.9），与应用「业务建议」页 `simulate_budget` 的概率加权口径（期望挽回 36.0 万 / 净 23.1 万 / 净 ROI 2.79）不同。统一采用应用口径，因为概率加权才是期望值，且页面可现场复现。
- README「17 张 EDA 图」订正为「11 张 EDA 图 + 6 张建模图」（总数 17，但分类说错了）。
- 测试条数 37 → **46** 在全站 8 个文件同步（README、architecture、demo、interview_qa、resume_bullets、views.py、架构图脚本、本文件），架构图已重新生成。
- 运营名单「口径说明」表新增一行，明确 A/B/C 按**累计消费**切、与「年化价值」（月费×12）不是一回事。

验证：`pytest tests` **47 passed / 0 failed（38.11s）**；`scripts/smoke_test_app.py` 8/8（退出码 0）；应用重启后 `_stcore/health` 返回 ok。

### 10.12 Power BI 施工物可执行化（2026-12-18，本轮新增）

| 项 | 内容 |
|---|---|
| 问题 | 施工单里的 `价值分层` DAX 只躺在 markdown 里，做第 2 页要边看文档边手打，容易打错列名或阈值 |
| 处理 | `powerbi/measures.dax` 末尾追加：`价值分层` 计算列（阈值 1500/4000，先判 A 再判 B，避免 4000 整重复计入）+ 三个该页专用度量（`各层流失率` / `各层累计消费占比` / `各层月费占比`），标签与施工单统一为 `A-高价值 / B-中价值 / C-低价值` |
| 施工单 | 计算列小节加一行指引：直接复制 `measures.dax` 末尾那段，列名必须叫 `价值分层` |
| 顺带修 | `src/app/views.py` 两处 `pivot_table` 显式写 `observed=False`（分类列交叉要保留空组合），消掉 pandas 2.2 的 FutureWarning，行为不变 |
| 验证 | UI 回归 `python -m scripts.ui_qa`：七页 × 三视口 **控制台错误 0、横向溢出 0**；截图全量重出（8 张，19:12~19:17）；`pytest` 47 passed 复跑通过 |

### 10.13 端到端复现验证：PDF 报告 + 运营名单（2026-12-18，本轮新增）

| 项 | 实测结果 |
|---|---|
| PDF 重跑 | `python -m src.report.build_report` 全流程 **8.4 秒**跑完，产物 10 页 / 2,332,435 字节；第 9 页「5.4 预算—收益测算」含图 9 预算—收益曲线（建议触达 3,067 人、净收益 24.6 万、阈值 0.37 行命中率 52.5% / 覆盖率 86.1%），与 `simulate_budget(300000, 60, 0.30)` 输出一致 |
| 附录补齐 | 交付物清单原只有 7 行（漏了风险名单、测试报告、架构图、面试材料、报告本身），补到 **12 行**；补后仍是 10 页，页数口径无需变动 |
| 名单重跑 | `python -m scripts.export_risk_list`：4 个工作表（风险名单 / 分层汇总 / 预算测算 / 口径说明）、名单 7,043 行、高风险 986 人、期望年损失合计 1,669,576.10，与报告一致 |
| 修掉一个真缺陷 | 口径说明里 `价值分层口径` 一行原来带 `<b>` 标签（从 Streamlit 文案顺手抄来的），Excel 里会原样显示 `<b>累计消费</b>`。已改为纯文本，并在 `test_05_exports.py` 加断言：口径说明任何单元格不得出现 `<b>` |
| 附带修正 | `docs/interview_qa.md` Q18 里为了讲清"两套阈值"直接写了 2,491 / 2,904，触发 `test_07` 的旧口径扫描。改为文字描述（同一批客户在网页和 PDF 里被算成不同人数），保留叙事、去掉魔数——**规则要能被规则自身遵守** |
| 验证 | `pytest tests` 47 条全过；PDF 页 9~10 目视核对（图 9 曲线、附录表） |

### 10.14 首页结论文案的口径修正 + 全量收益断言（2026-12-18，本轮新增）

| 项 | 内容 |
|---|---|
| 发现的坑 | README「一句话结论」写"按 5 分位触达 30% 的人可以覆盖约 71% 的流失客户，折算年化可挽留收入约 7.0 万元"——30% 与 71% 是**测试集 1,409 人**口径，7.0 万也是测试集口径，但句子主语听起来像全量 7,043 人。读者会误以为整个客户池只能救出 7 万 |
| 处理 | 拆成两句：① 测试集结论（AUC 0.843 / PR 0.660）；② 钱怎么算——测试集 452 人触达、召回 68.4%、月费捕获 71.4%、年化 7.0 万；同阈值放到全量池：触达 2,150、命中 1,336（精确率 62.1%、覆盖 71.5%）、期望挽回 36.0 万、投入 12.9 万、净 23.1 万（ROI 2.79）。边界声明同步写成"测试集口径 69,965 / 全量口径 36.0 万" |
| 加断言 | 新增 `test_readme_full_pool_roi_matches_simulator`：用 `score_frame` + `model_meta.threshold` 现算全量触达/命中/期望挽回，再要求 README 里出现这三个数。**测试条数 46 → 47**，README / demo / architecture / interview_qa / resume_bullets / views 页脚 / 架构图脚本 / 测试报告 全站同步 |
| 去硬编码 | PDF 附录原来写"自动化测试报告（46 条）"，每加一条测试就要改报告。改成"（pytest 全绿）"，条数只在 `test_report.md` 与 README 维护，PDF 不再重复承载易变数字 |
| 验证 | `pytest tests` **47 passed**；PDF 重建 10 页 / 2,333,137 字节；架构图重生成（326,998 字节）；应用重启后 `_stcore/health` = ok |

### 10.15 一键回归脚本 verify_all（2026-12-18，本轮新增）

| 项 | 内容 |
|---|---|
| 动机 | 「37/46/47 条全绿」这类结论一直靠人一条条敲命令拼出来，评审者要复现得自己找文档。做成一条命令，把四关串起来 |
| 新增 | `scripts/verify_all.py`：① 原始数据 SHA-256 与阶段一基线比对 ② `pytest` 全量（走 junitxml 取准确用例数，不解析 -q 汇总行——重定向时那行会消失） ③ `smoke_test_app.py` 七页 + 批量打分 ④ 产物体检（PDF 页数与体积、模型文件、架构图、24 条 SQL 结果、风险名单 xlsx） |
| 产物 | `reports/docs/verification_report.md`：步骤 / 结果 / 摘要 / 耗时的表格 + 失败详情区，带生成时间；失败不中断，跑完看全貌 |
| 实测 | 首次运行 **52.8 秒**，四项全过：指纹 7043×21 SHA-256 前缀 `16320C9C1EC7…`、pytest **47 条 47 通过**（34.8s）、冒烟 **8/8**（16.1s）、产物 5 项齐（PDF 10 页 / 2278 KB、模型 369 KB、架构图 319 KB、SQL 24 条、名单 2026-12-18） |
| 已接入 | README 第 6 节新增第 7 步命令；第 7 节交付物清单加一行 |

### 10.16 简历要点里的同一个口径错误（2026-12-18，本轮新增）

| 项 | 内容 |
|---|---|
| 问题 | `docs/resume_bullets.md` 版本 A 写"按分位触达 32% 客户可覆盖 71% 流失"——32% 是测试集口径（452/1,409），但 71% 是**月费捕获率**，客户召回只有 68.4%。又是"把捕获率当覆盖率"，与上一轮 README 修的是同一个错，只是换了文件 |
| 版本 B 同样 | "按十分位触达 30% 客户覆盖约 71% 流失，情景年化可挽留收入约 7 万元"——前半句用全量十分位口径（前 30% 累计捕获 70.6%，阈值口径 71.5%，其实站得住），后半句却是测试集 7 万，两句话不在同一人群上，差 5 倍 |
| 处理 | A 版改为：全量触达 30% 覆盖 71.5%（命中率 62.1%）、测试集召回 68.4% / 月费捕获 71.4% / 年化 7 万（全量 36 万）。B 版改为全量单一口径：覆盖 71.5%、年化 36 万、净 23 万、ROI 2.79 |
| 加断言 | `test_demo_script_numbers_reachable` 扩一条：演示脚本与简历里不得出现"覆盖 71%"（正则 `覆盖\s*约?\s*71%`），且简历必须写明客户召回 68.4%。**测试条数不变（47）**，只在已有用例里加断言，避免又触发一轮全站条数同步 |
| 核算留痕 | 阈值 0.3692 全量：触达 2,150（30.5%）、命中 1,336、召回 71.5%、精确 62.1%；十分位累计捕获 前10% 31.2% / 前20% 54.5% / 前30% 70.6% / 前40% 82.9% |

### 10.17 PDF 正文全面现算 + 抓到两个真错（2026-12-18，本轮新增）

| 项 | 内容 |
|---|---|
| 背景 | 上一轮只把第 3 节（交叉极值 / A、B、C 分层 / K-Means）改成从 `eda_facts.json` 现算，执行摘要四条结论、第 1 节口径段、第 2 节（合同 / 付款 / 网络 / 在网时长）、第 5.2 节建议仍是手写数字——数字对，但没有断言保护，改一次阈值就要人工核五六个文件 |
| 本轮改造 | `src/report/build_report.py` 开头统一算出 `contract_rate` / `pay_rate` / `net_rate` / `auto_rate` / `curve`（`facts["tenure_curve"]`）/ `dev_median_pct` / `n_dev_over5` / `seg`（A、B、C 三层），执行摘要、第 1 节、第 2 节、第 5.2 节全部改为 f-string；在网时长那句由 `tenure_curve` 自动拼出 12 个分箱，不再手写 12 个百分比 |
| **真错 1** | 原文「手动付款客户流失率是自动扣款的 **2.7 倍**」。实测电子支票 45.29% ÷ 自动扣款合计 15.98%（银行转账 16.71% / 信用卡 15.24%）= **2.83**，2.7 是拿电子支票单比银行转账算出来的。已改为「电子支票客户流失率是自动扣款客户（16.7% / 15.2%，合计 16.0%）的 2.8 倍」 |
| **真错 2** | 原文「A 层客户……贡献 **60% 收入**」。60% 是**累计消费额（TotalCharges）占比 59.95%**，按期月费占比只有 34.14%——正是 D-11 / P-03 记过的口径混用。执行摘要与第 3 节均改为「贡献 60% 的累计消费额」「累计消费占比」 |
| 排版修 | ① 在网时长句改现算后重复了首箱（「从 0–5 月 54.3% 起……0–5 月 54.3%、」），已去掉；② K-Means 段落末句被挤到单独一行只剩一个「。」，句子改短后消除；③ 图 4（`08_value_segments.png`）原始宽高比 3.47，缩到 16 cm 宽只剩 4.6 cm 高，三个子图标题与轴标签互相压字——`figsize` 17×5 → 17×5.4、`wspace` 0.38 → 0.45，第三子图标题改为「各价值层累计消费贡献占比」，纵轴改「累计消费占比（%）」 |
| 图数订正 | README「11 张 EDA 图 + 6 张建模图」→ **11 + 7**（12–18 实际 7 张）；目录树「17 张分析图」→ 18；`scripts/build_architecture_diagram.py` 里「建模 6 图」→ 7 并重新生成 `00_architecture.png`（326,690 B）；`docs/architecture.md` 同步 18 张；`reports/docs/eda_summary.md` 图表清单因重跑 EDA 补齐到 00–18 共 19 项 |
| 新断言（不加用例数，47 不变） | `test_report_artifacts_exist` 再扩三条：① 源码必须含 `contract_rate` / `pay_rate` / `net_rate` / `tenure_curve` / `auto_rate`；② 禁止出现「月付 42.7%」「两年 2.8%」「在网 0–5 个月流失率 54.3%」「电子支票 45.3%」「光纤客户流失 41.9%」「77.3% 真实流失」「是自动扣款的 2.7 倍」等写死串；③ README 的图数必须等于 `reports/figures` 实际文件数（1–11 为 EDA、12–18 为建模） |
| 验证 | `python -m scripts.verify_all` 四关全绿：指纹 7043×21、pytest 47 条 37.2s、冒烟 8/8、产物 PDF 10 页 / 2,314 KB、模型 369 KB、架构图 319 KB、SQL 24 条、名单齐；PDF 第 2、4、5、6、8 页逐页目视核对（42.7% / 2.8% / 15 倍、54.3%→8.5% 曲线、60.0% 累计消费额、2.8 倍自动扣款） |

### 10.18 指标口径字典（脚本生成，测试逐字校验）（2026-12-18，本轮新增）

| 项 | 内容 |
|---|---|
| 动机 | 同一个数字散在 README、PDF、Streamlit 七页、Power BI 施工单、面试问答、简历、演示脚本、测试报告八类文件里。前四轮一直在"发现一处改一处"，本质仍是人工同步。这一轮换成"文档由代码生成" |
| 新增 | `scripts/build_metrics_dictionary.py`：从 `churn_clean.csv`、`logs/eda_facts.json`、`models/eval_metrics.json`、`model_meta.json`、`reports/lift_by_decile.csv` 现算，再用 `src.app.data.score_frame` + `src.app.roi.simulate_budget` 复现全量口径，输出 `docs/metrics_dictionary.md`（7 节：客户与收入结构 / 单维度流失率 / 价值分层 / 模型 / 全量运营 / 风险分档 / 口径红线） |
| 关键设计 | 字典里的风险分档、ROI、十分位都不是抄文档：`score_frame` 打全量分 → 分档统计人数、平均预测概率、年化价值、期望年损失；`simulate_budget(30 万)` 给出建议触达 3,067 人、命中 1,609、覆盖 86.1%、净 246,344、ROI 2.34。和网页、名单 xlsx 走的是同一份代码 |
| 校验方式 | `python -m scripts.build_metrics_dictionary --check`；并在 `test_report_artifacts_exist` 里加一条：`docs/metrics_dictionary.md` 必须逐字等于 `build_text()` 的现算结果。**用例总数仍是 47**（只在已有用例里加断言） |
| 顺带发现 | ① 字典第一次生成时暴露 `年化流失收入 1,669,570` 与风险分档"期望年损失合计 1,669,576.09"几乎相等——不是巧合，是模型概率校准良好的旁证（Σp·12·月费 ≈ 实际流失者 12·月费），已写进字典第 6 节语境；② 旧记录里"高风险 986 人（77.18%，年化敞口 706,705.92）"把**期望年损失**误称"年化敞口"（后者的正确值是 957,026.40），字典里两列分开列出 |
| 文档接线 | README 第 6 节加第 8 步生成命令、第 7 节交付物加一行、目录结构加"指标口径字典"；`docs/interview_qa.md` Q18 由"三层治理"升级为"四层治理"，补第四层即字典 + 逐字比对 |
| 验证 | `python -m scripts.verify_all` 全绿：48→仍 47 条（41.8s）、冒烟 8/8、PDF 10 页 / 2,314 KB。`--check` 通过 |

### 10.19 一键回归升到「交付物关」+ Power BI 证据目录（2026-12-18，本轮新增）

| 项 | 内容 |
|---|---|
| `verify_all` 增强 | 产物关从 5 项扩到 7 项：新增「**口径字典是否过期**」（文件与 `build_metrics_dictionary.build_text()` 逐字比对）和「**Power BI 施工物是否同源**」（`powerbi/measures.dax` 必须含 1500 / 4000 阈值，`docs/powerbi_pages_build_sheet.md` 的验收真值必须等于数据现算的 A/B/C 人数） |
| 实测口径 | 产物关耗时从 0.0s 升到 3.2s（多读一次清洗 CSV + 生成字典文本），总耗时仍 57s 左右；报告摘要里直接打印「口径字典 与现算一致；Power BI 施工物 A/B/C 验收真值 1,648/1,723/3,672 与 DAX、施工单一致」 |
| 文档路径审计 | 临时脚本扫 README / PROJECT_PROGRESS / docs/*.md 里反引号包住的路径，发现两条引用指向不存在的 `reports/powerbi/page1.png`（施工指南与施工单里的截图 TODO），其余均为命令、环境变量或通配符，属正常 |
| 处理 | 新建 `reports/powerbi/`，放入第 1 页当前状态截图 `page1_当前状态_20261218.png`（90 KB），并写 `reports/powerbi/README.md`：明确「**部分完成**」、4 张卡里哪 3 张还没换度量、4 页各要做什么、以及离线改包与 GUI 自动化两条路为何不可行（避免后人重复踩坑）。两份施工文档的截图 TODO 补上「目录已建，现状见 README」 |
| 依赖复核 | `requirements.txt` 23 条与 `pip freeze` 逐条比对（去掉行内注释后）全部一致，无漂移 |
| 应用状态 | `http://localhost:8501/_stcore/health` 返回 200 / ok，七页可用 |
| 交付判定 | 十阶段里九阶段完成并自动化校验；阶段六 Power BI 维持「部分完成」，证据与人工施工单齐备，属可交付状态（面试/答辩时可如实说明剩余为人工操作） |

### 10.20 阶段六收口：Power BI 四页看板真正做完（2026-12-18，本轮新增）

阶段六从「部分完成」改为「**完成**」。核心是放弃「改 pbix 二进制」，改走 **PBIP 文本工程**：pbix 有内容级签名（离线改一个空格就变空白报表，四个探针已证），但 Power BI「另存为」导出的 PBIP 没有签名，`.Report` 是 PBIR JSON、`.SemanticModel` 是 TMDL，全部可脚本生成。

| 项 | 内容 |
|---|---|
| 生成器 | 新增 `scripts/build_pbip.py`（约 700 行）：以 `powerbi/pbip_base/churn_clean.base.tmdl` 为基线注入 **1 个计算列 `价值分层`**（`SWITCH(TRUE(), TotalCharges>=4000,"A 高价值", >=1500,"B 中价值","C 长尾")`）+ **24 条度量**，再生成 4 页 × 33 个视觉对象（card / barChart / textbox） |
| 页面 | 01 客户流失总览（6 KPI 卡 + 5 张流失率条形图）／02 结构与交叉（付款×合同、网络×合同系列图 + 订阅数、技术支持）／03 价值分层（6 KPI 卡 + 5 图）／04 行动建议（6 条文案 + 2 张敞口图）；画布 1920×1080、FitToPage |
| 正式产物 | `powerbi/churn_dashboard.pbix` **413,870 B / 4 页**（Power BI 实测显示「第 4 页(共 4 页)」，标题无「Power BI 项目」后缀，即普通 pbix）；`powerbi/churn_dashboard_4pages.pbit` 43,663 B 模板；`powerbi/pbip/` 文本工程入库 |
| 证据 | `reports/powerbi/churn_dashboard_4pages.pdf`（801,481 B / 4 页，最终版，第 4 页 10pt 折行无裁切）+ 4 张 3075×1763 PNG（150 dpi 由 PDF 渲染，装 `pymupdf`） |
| 踩坑一：TMDL 语法 | `//` 注释非法（`InvalidLineType`）；表级 `lineageTag` 必须紧跟 `table` 行，否则 `Invalid indentation`；漏写 `table churn_clean` 首行会报 `Line 2 Property`。故改为「基线文件 + 程序化插入」而非整文件手写 |
| 踩坑二：卡片缩写 | 数字被缩成「7 千 / 456 千」→ 增 5 条 `FORMAT(...,"#,##0")` 文本度量供卡片；新版 `cardVisual` 藏不掉字段名小标签 → 退回经典 `card` + Values 角色 + `categoryLabels show=false` |
| 踩坑三：表格 | `tableEx` 4 列只渲染 1 列，schema 原因未查明 → 本看板全部改用 `barChart`，不硬碰 |
| 踩坑四：落回 pbix | PBIP 模式下「另存为」只能出 PBIP。正解：PBIP → 导出「Power BI 模板(.pbit)」→ 重开 pbit →「保存复制」选 `powerbi/` → 只填短名 `churn_dashboard.pbix` → 保存。对话框里**绝不能用 UIA 匹配 `*pbix*`**（会命中文件行、把文件名改脏），只能写 AutomationId=1001 的编辑框 |
| 踩坑五：文本框溢出 | PBIP 的 textbox 不做显式分段就会溢出，被右侧条形图遮住（12pt 版第 4 页右侧被裁）。`wordWrap` 在 Admin 级 schema 里没有可用写法，只能自己按像素估算折行：最终 body **10pt** + 标点优先折行（12 段、无孤行、无裁切），max_px = 框宽 − 30 |
| 踩坑六：保存对话框选中项劫持文件名 | 「另存为」对话框里若列表有文件处于选中态，**文件名编辑框的内容会被忽略**，保存时按选中项覆盖（本轮撞到会覆盖 `churn_dashboard_v1_4cards.pbix`）。解法：先点目录再点空白取消选中，或先把旧文件复制到临时目录备份、允许覆盖后再换名还原 |
| 自查抓到的口径错 | 行动页文案手写「A 层降 14.8% / 贡献 60.0%」，而看板现算是 **14.7% / 59.9%**（pandas 复核 14.745% / 59.948%）。改文案 → 重生成 PBIP → 重导 pbit → 重存 pbix，当前 pbix 内已是修正值 |
| 自动校验 | `verify_all` 产物体检新增「**Power BI 看板**」：4 页 / 视觉对象 ≥25 / 含 `流失率·月度收入·A层流失率` / 视觉对象实际引用度量 ≥10 / pbix >400 KB。`tests/test_07_doc_consistency.py` 新增 3 条（页数与每页视觉对象数、度量能在 TMDL 解析、pbix+pbit+PDF+4 PNG 齐备），用例总数 47 → **52**（页数/度量 3 条 + DAX 库同源 1 条 + 行动文案现算 1 条） |
| 文档同步 | `reports/powerbi/README.md` 全文重写为「已完成」并补复现步骤与踩坑清单；README / architecture / demo_script / interview_qa / resume_bullets 的测试条数统一改 60（47 → 52 → 60，新增 5 条 PBIP/Power BI 用例 + 8 条 SHAP 归因用例）；本表阶段六、阶段九状态更新 |

### 10.21 SHAP 归因进名单（2026-12-18 晚）

阶段六收口后补的一层：模型给概率，名单得给理由，否则运营拿到 0.93 也不知道开口说什么。

| 项 | 内容 |
|---|---|
| 新增模块 | `src/app/explain.py`：固定背景的 TreeExplainer + 按原始特征聚合 + 中文口语化（`在网月数 1 个月（推高 +0.85）`） |
| 抓到的真问题 | 原来直接 `TreeExplainer(clf).shap_values(X)`，**背景就是传进来的这一批数据**，同一客户单独算 −0.64（拉低）、混进 7043 行算 −0.63、放进 3 行小批次算 **+0.57（推高）**——方向反了。这种数放进名单会直接误导外呼话术 |
| 修法 | ① 背景固定为清洗数据分层抽样 200 行（`random_state=42`），不再随批次变化；② 同一原始特征的所有独热列相加再解释（单看 `Contract_Month-to-month` 会被 tenure/TotalCharges 分摊信用而出现反直觉符号）；③ 关掉 shap 自带的可加性断言（它拿 predict_proba 比 log-odds，分类器上误报），改用自写的 `additivity_check` 对 `decision_function` 校验 |
| 实测 | 稳定性：同客户单独算 vs 混批算最大差 **0.0**；可加性：base+ΣSHAP 与 decision_function 最大误差 **3.5e-08**；方向一致率 **100%**（月付 +0.58 / 两年合约 −1.02 / 光纤 +0.27 / 电子支票 +0.19 / 新客 tenure +0.61）；全量 7043 行出主因 **12.5s** |
| 下游打通 | `exports.build_risk_frame`/`build_csv`/`build_workbook` 带「主因」列（xlsx 列宽 72）；`scripts/export_risk_list.py` 默认生成主因；Streamlit 批量打分结果表与 CSV 下载带主因；单客户页改用同一模块（原写法也是单行当背景，同病） |
| 名单实测 | `reports/risk_list/客户流失风险名单_2026-12-18.xlsx` 654,785 B、CSV 2,018,687 B，7,043 行零空主因，概率单调降，平均 57.3 字/条 |
| 用例 | 新增 `tests/test_08_explain.py` 8 条，52 → **60** 全绿；`test_07` 的"文档条数=实际收集数"断言同步把 README / demo_script / architecture / interview_qa / resume_bullets / 架构图 改成 60 |
| 明确没做 | 没做 SHAP 交互图（force plot 在 Streamlit 里渲染不稳），只做静态条形图 + 文字主因；没做批量解释的缓存（12.5s 每次重算，量级可接受，真要上生产再加 parquet 缓存） |

### 10.22 演示视频 + 可部署包（2026-12-18 深夜）

| 项 | 内容 |
|---|---|
| 演示视频 | `reports/demo/客户流失分析系统_演示视频.mp4`：1920×1080 / 25fps / 2 分 58 秒 / 4.9 MB / H.264+AAC，10 幕（封面→概览→画像→分群→单客户→名单主因→ROI→模型→Power BI→架构），TTS 旁白 + 底部字幕 |
| 视频可复现 | `scripts/build_demo_video.py`（帧 + 合成一体，ffmpeg 走 `imageio-ffmpeg` 自带二进制，不污染 PATH）+ `reports/demo/scenes.json`（每幕时长/字幕/旁白文件）+ `reports/demo/vo/*.mp3`（10 段旁白，1.2 MB） |
| 画面来源 | 全部真实产物：Streamlit 七页截图（`scripts/ui_shot.py` 现截）、风险名单前 6 行由 xlsx 现渲染、Power BI page1/page3 导出 PNG、架构图。没有一张示意图 |
| 部署：依赖锁定 | `deploy/requirements-lock.txt`（streamlit 1.40.1 / pandas 2.2.3 / numpy 1.26.4 / scikit-learn 1.5.2 / shap 0.46.0 等 11 个包） |
| 部署：容器化 | `Dockerfile`（python:3.11-slim + libgomp1 + fonts-noto-cjk，HEALTHCHECK 打 `/_stcore/health`）、`docker-compose.yml`、`.dockerignore` |
| 部署：公开链接 | `scripts/start_tunnel.ps1`（cloudflared 快速隧道）+ `docs/deploy.md` 四种跑法与验收清单 || 为云端做的取舍 | 把 `data/processed/churn_clean.csv`（1.33 MB）与 `models/churn_model.pkl`（378 KB）从 gitignore 里放出并入库——云端 clone 下来没有 CSV 就跑不出图；原始 `data/raw` 仍不入库 |
| 实测 | `verify_all` 四关全过：数据指纹 ok / pytest **60 条 60 通过**（47.9s）/ 冒烟 8/8 / 产物体检 PDF 10 页、pbix 4 页 33 视觉对象 25 度量；视频抽帧核对 6 处、音轨 mean -20.2 dB / max -1.5 dB |
| 明确没做 | Docker 镜像**未实跑**（本机没装 Docker Desktop）；Streamlit Cloud 需用户自己的 GitHub 授权，我只把仓库侧条件补齐；**公网地址没做出来**——本机与云主机出网均被中间代理拦（cloudflared 无域名回显、localhost.run 22 端口 refused、pinggy 无回显、tunnelmole 证书错误→302、云主机访问 api.trycloudflare.com 返回 503），详见 `docs/deploy.md` D 节 |

### 10.5 下一步（可选，非阻塞）

1. ~~Power BI 第 1 页 KPI 卡换装 → 第 2~4 页视觉对象~~（已于 10.20 完成，看板四页交付）。
2. 如需出视频：按 `docs/demo_script.md` 录 5 分钟版。
3. 若拿到多期数据：补 cohort 留存 / 生存分析，再考虑 uplift 建模。

### Power BI 手工点法（历史记录，已被 10.20 的 PBIP 路线取代）

> 下面这套 GUI 手工点法是最早「只能人工点」阶段的记录，现已被 `scripts/build_pbip.py` + PBIP 路线取代，保留仅供复盘。

- **视图切换只能用左侧导航图标坐标**：报表 `(41,270)`、表格 `(41,330)`、模型 `(41,390)`。UIA 里同时存在多组同名 `TabItem`（报表视图/表格视图/模型视图/DAX 查询视图/TMDL 视图），`SelectionItemPattern.Select()` 会命中隐藏的那一份，点了没反应还可能跳到别的视图。
- **窗口会"跑丢"**：执行 Ctrl+S 后主窗口可能被移到 `(-21333,-21333)` 且尺寸缩成 `158×26`，UIA 枚举不到子元素。修复：`ShowWindow(hwnd,9)` + `SetWindowPos(hwnd,0,0,0,2160,1380,0x40)`，之后 UIA 树恢复 884 个元素。
- **新建视觉对象必须先在空白画布点击取消选中**，否则点可视化库图标是把当前视觉对象"换类型"，不会新建。
- **字段入槽靠拖拽**：从右侧字段列表把字段拖到指定槽（`值`/`类别`），比勾选复选框更可控（勾选总是落进 `类别`）。拖拽需慢速：按下→5 步小位移→20 步走向目标→停顿 600ms→松手。
- **聚合方式**：点芯片右侧 chevron（值芯片在 x≈1827）弹出菜单，聚合项是 **CheckBox**（求和/平均值/最小值/最大值/计数(非重复)/计数/标准偏差/差异/中值），坐标从 `AutomationElement.RootElement` 里找（菜单不在主窗口树里）。chevron 右边 20px 才是 ✕「删除字段」，别点错。
- **卡片数值口径校验**：卡片视觉对象的 UIA `Name` 形如 `ChurnFlag 的总和, 2 千 卡片`，能读到"显示值"，是核对数字的可靠手段（本机 Read 图片工具本轮持续报 `RESOURCE_UPLOAD_UNKNOWN_ERROR`，无法靠截图目视核验）。

