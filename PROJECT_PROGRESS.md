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
| 六 | Power BI 看板 | ⏳ 部分完成 | ✅ 语义层视图（6 个，已对账）+ DAX 库 + 四页版式手册 + **`powerbi\churn_dashboard.pbix`（382 KB，已导入 churn_clean 30 列，第 1 页 4 张 KPI 卡片图建成：客户数 / 流失客户 / 月度收入 / 平均月费，各 300×110 横排）**；⬜ 第 2~4 页视觉对象待建（见 D-09） |
| 七 | Streamlit 交互系统 | ✅ 完成 | 7 页全部通过 AppTest 冒烟测试（8/8），真实 MySQL 数据源 + CSV 兜底 |
| 八 | 业务分析报告（PDF） | ✅ 完成 | `reports/客户流失分析报告.pdf`（9 页，2.1 MB，含 8 张图 / 4 张表，已逐页目视核验） |
| 九 | 测试与质量验收 | ⬜ 未开始 | — |
| 十 | GitHub / 简历 / 作品集 | ⬜ 未开始 | — |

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
| 业务换算 | 触达 452 人（32.1%）命中 256 人；TP 月费 19,434.80，捕获率 71.4%；按 30% 挽留率年化可挽回约 69,965 |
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
| 产出 | `reports/客户流失分析报告.pdf`，A4 共 **9 页**，2.1 MB，中文雅黑，图表编号 1–8 |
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

**已知缺陷（下轮优先修）**

| 编号 | 现象 | 影响 | 修法 |
|---|---|---|---|
| P-01 | 卡片大数字被自动缩写：客户数显示「7.043 千」、流失客户显示「2 千」（真值 1,869）、月度收入显示「456.12 千」；平均月费 64.76 正常 | 流失客户 1,869 被四舍五入成「2 千」，读板时容易误读，验收不通过 | 根因：模型列默认为「自动」显示单位。三条路按优先级试：①「表格视图」选中列 → 列工具「格式」下拉改「整数」/点「千分位样式」；②建 DAX 度量值并用 `FORMAT(...,"#,##0")` 返回文本（卡片可直接显示文本）；③手动在格式窗格改 |
| P-02 | 字段显示名仍是 `customerID 的计数` 这类原始名，不是「客户数」 | 看板可读性差 | 用芯片 chevron 菜单的「针对此视觉对象重命名」逐张改名 |

### Power BI 自动化操作手册（实测，2026-12-18）

- **视图切换只能用左侧导航图标坐标**：报表 `(41,270)`、表格 `(41,330)`、模型 `(41,390)`。UIA 里同时存在多组同名 `TabItem`（报表视图/表格视图/模型视图/DAX 查询视图/TMDL 视图），`SelectionItemPattern.Select()` 会命中隐藏的那一份，点了没反应还可能跳到别的视图。
- **窗口会"跑丢"**：执行 Ctrl+S 后主窗口可能被移到 `(-21333,-21333)` 且尺寸缩成 `158×26`，UIA 枚举不到子元素。修复：`ShowWindow(hwnd,9)` + `SetWindowPos(hwnd,0,0,0,2160,1380,0x40)`，之后 UIA 树恢复 884 个元素。
- **新建视觉对象必须先在空白画布点击取消选中**，否则点可视化库图标是把当前视觉对象"换类型"，不会新建。
- **字段入槽靠拖拽**：从右侧字段列表把字段拖到指定槽（`值`/`类别`），比勾选复选框更可控（勾选总是落进 `类别`）。拖拽需慢速：按下→5 步小位移→20 步走向目标→停顿 600ms→松手。
- **聚合方式**：点芯片右侧 chevron（值芯片在 x≈1827）弹出菜单，聚合项是 **CheckBox**（求和/平均值/最小值/最大值/计数(非重复)/计数/标准偏差/差异/中值），坐标从 `AutomationElement.RootElement` 里找（菜单不在主窗口树里）。chevron 右边 20px 才是 ✕「删除字段」，别点错。
- **卡片数值口径校验**：卡片视觉对象的 UIA `Name` 形如 `ChurnFlag 的总和, 2 千 卡片`，能读到"显示值"，是核对数字的可靠手段（本机 Read 图片工具本轮持续报 `RESOURCE_UPLOAD_UNKNOWN_ERROR`，无法靠截图目视核验）。

