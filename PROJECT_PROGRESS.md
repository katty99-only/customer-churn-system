# 项目进度台账（PROJECT_PROGRESS）

> 本文件是项目**唯一可信的完成度依据**。
> 规则：只有「实际运行并通过验收」的条目才标记 ✅；只写代码未跑通的标记 ⏳；未开始的标记 ⬜。

**项目路径**：`D:\项目制作\customer-churn-system`
**启动日期**：2026-12-18
**当前阶段**：阶段一已完成（待验收） → 准备进入阶段二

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
| Power BI Desktop | ✅ | **2.161.851.0**（2026-12 版），静默安装至 `D:\PowerBI`（2.77 GB），C 盘无残留；缓存目录已用目录联接重定向到 `D:\PowerBI\cache`；启动测试通过 |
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
| 二 | 数据清洗与预处理 | ⬜ 未开始 | — |
| 三 | MySQL 数据库建设 + SQL 分析 | ⬜ 未开始 | — |
| 四 | Python 探索性分析（EDA + 分群） | ⬜ 未开始 | — |
| 五 | 机器学习流失预测 | ⬜ 未开始 | — |
| 六 | Power BI 看板 | ⬜ 未开始 | — |
| 七 | Streamlit 交互系统 | ⬜ 未开始 | — |
| 八 | 业务分析报告 | ⬜ 未开始 | — |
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

## 四、遗留问题与决策记录

| 编号 | 问题 | 决策 | 状态 |
|---|---|---|---|
| D-01 | 系统无 MySQL | 用 MySQL 8.0.28 便携版，装于 `D:\mysql_churn`（ASCII 路径），端口 3307，不注册系统服务 | ✅ 已完成并连通 |
| D-02 | 系统无 Power BI Desktop | 静默安装官方 x64 版到 `D:\PowerBI`（参数 `INSTALLLOCATION`），缓存用 junction 迁到 D 盘 | ✅ 已完成并启动验证 |
| D-03 | TotalCharges 11 个空值 | 判定为业务合理缺失（tenure=0 新客户），阶段二填充 0 并留痕 | 已决策 |
| D-04 | 6 个服务字段含 "No internet service" | 保留原值做业务分析；建模时做两套编码（合并 No / 保留三态）对比 | 已决策 |
| D-05 | 无 RFM 所需字段 | 客户分群改为「价值 M + 生命周期 L」二维分层，禁止称标准 RFM | 已决策 |

---

## 五、下一步（阶段二）

1. 编写 `src/data/load_data.py`（统一数据入口，保证只读原始文件）。
2. 编写 `data_cleaning.py`：TotalCharges 转数值、tenure=0 处理、类型统一、类别标准化、异常值校验。
3. 输出 `data/processed/churn_clean.csv` 与 `reports/docs/data_quality_report.md`（含清洗前后对比）。
4. 验证脚本可重复执行且不修改原始数据（用 SHA-256 前后比对）。
