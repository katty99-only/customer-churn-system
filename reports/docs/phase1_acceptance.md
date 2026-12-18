# 阶段一验收报告

**阶段**：项目初始化与数据获取
**日期**：2026-12-18
**项目路径**：`D:\项目制作\customer-churn-system`
**结论**：**通过验收**（3 项外部依赖缺失已给出明确处置方案，不影响阶段一目标）

---

## 一、验收项逐条核对

| # | 验收要求 | 实测结果 | 判定 |
|---|---|---|---|
| 1 | Python 可以正常运行 | Python 3.11.5 虚拟环境创建成功，23 项依赖导入无报错 | ✅ 通过 |
| 2 | 数据能够正常读取 | `pd.read_csv` 读取 7,043 行 × 21 列，无解析异常 | ✅ 通过 |
| 3 | 字段与原始数据一致 | 21 个字段与 IBM 官方文档完全一致，无增删改 | ✅ 通过 |
| 4 | 数据来源可以追溯 | 记录官方文档页、实际下载 URL、获取日期、970,457 字节、SHA-256 | ✅ 通过 |
| 5 | 原始数据不可被覆盖 | 原始文件置于 `data/raw/`，所有脚本以只读方式打开 | ✅ 通过（机制已确立） |
| 6 | 环境配置可复现 | `requirements.txt` 固定版本号 + `docs/environment.md` 记录创建步骤 | ✅ 通过 |
| 7 | MySQL 可用 | 便携版 MySQL 8.0.28 已初始化并连测试通过（端口 3307） | ✅ 通过（补充完成，见第四节） |
| 8 | Power BI 可用 | 已装 2.161.851.0 至 `D:\PowerBI`，启动测试通过 | ✅ 通过（补充完成，见 4.2） |

---

## 二、做了什么（可复核的事实）

### 2.1 环境实测

```
Python      3.11.5 (Anaconda D:\anaconda3\python.exe 创建 venv)
pip         23.2.1
Git         2.56.0
MySQL       未安装（where mysql 无结果，服务列表无 MySQL 项）
Power BI   未安装（Program Files 与 WindowsApps 均无 PBIDesktop）
Docker      未安装
D 盘剩余    161 GB
```

### 2.2 依赖安装结果

25 个直接依赖 + 传递依赖全部装成功，关键版本：

| 包 | 版本 | 包 | 版本 |
|---|---|---|---|
| pandas | 2.2.3 | scikit-learn | 1.5.2 |
| numpy | 1.26.4 | imbalanced-learn | 0.12.4 |
| matplotlib | 3.9.2 | shap | 0.46.0 |
| seaborn | 0.13.2 | SQLAlchemy | 2.0.36 |
| streamlit | 1.40.1 | PyMySQL | 1.1.1 |
| plotly | 5.24.1 | jupyter | 1.1.1 |

导入冒烟测试一次通过，无版本冲突。

### 2.3 数据获取与校验

| 项 | 值 |
|---|---|
| 数据集 | IBM Telco Customer Churn（IBM 官方 GitHub 仓库原文件） |
| 下载 URL | `https://raw.githubusercontent.com/IBM/telco-customer-churn-on-icp4d/master/data/Telco-Customer-Churn.csv` |
| 获取时间 | 2026-12-18 |
| 文件大小 | 970,457 字节（与官方一致） |
| SHA-256 | `16320C9C1EC72448DB59AA0A26A0B95401046BEF5D02FD3AEB906448E3055E91` |
| 行 × 列 | 7,043 × 21 |

### 2.4 数据体检结论（脚本 `scripts/00_inspect_raw.py` 实测）

**通过项**

- customerID 唯一（7,043 个不同值），无重复客户
- 无完全重复行
- Churn 仅 {No, Yes} 两类，无未知标签；流失 1,869 人，**流失率 26.54%**
- 无空表、无乱码、无列错位

**发现的问题（1 个真问题 + 3 个需说明的现象）**

| 问题 | 实测证据 | 判断与处置 |
|---|---|---|
| TotalCharges 有 11 个空白字符串 | 空白行的 tenure 取值全为 0 | 业务合理缺失（新入网客户尚无累计账单）→ 阶段二填 0 并留痕 |
| tenure 有 11 个 0 值 | 与上述 11 行完全对应 | 不删除，保留为"新客户"群体，分析时单独观察 |
| 6 个服务字段含 "No internet service" | 各 1,526 条，恰等于 InternetService=No 的数量 | 非缺失，是一致性状态值 → 分析保留，建模时做两套编码对比 |
| TotalCharges ≠ MonthlyCharges × tenure | 中位相对偏差 2.00%，1,371 行偏差 > 5% | 现价 vs 历史累计的正常差异 → **不做"修正"**，避免制造伪数据 |

---

## 三、交付物清单

| 类别 | 文件 | 说明 |
|---|---|---|
| 配置 | `requirements.txt` | 25 个固定版本依赖 |
| 配置 | `.gitignore` | 排除 venv、缓存、原始数据、模型 |
| 文档 | `README.md` | 项目定位、结构、技术栈、快速开始 |
| 文档 | `docs/data_source.md` | 数据来源、下载命令、SHA-256、局限声明 |
| 文档 | `docs/data_dictionary.md` | 21 字段含义、实测取值分布、建模注意事项、能力边界 |
| 文档 | `docs/environment.md` | 环境搭建与 C 盘零写入策略 |
| 文档 | `PROJECT_PROGRESS.md` | 进度台账与决策记录 |
| 脚本 | `scripts/00_inspect_raw.py` | 只读体检，输出 MD + JSON |
| 报告 | `reports/docs/raw_data_profile.md` | 逐字段画像 |
| 报告 | `reports/docs/phase1_acceptance.md` | 本文件 |
| 数据 | `data/raw/Telco-Customer-Churn.csv` | 原始数据（只读） |
| 结果 | `logs/raw_data_profile.json` | 机器可读的体检结果 |

### 目录实际结构

```
customer-churn-system/
├── data/{raw,processed,external}
├── sql/
├── src/{data,analysis,model,app}
├── notebooks/
├── scripts/00_inspect_raw.py
├── reports/{figures,docs}
├── dashboards/
├── models/
├── tests/
├── logs/
├── docs/{data_source.md,data_dictionary.md,environment.md}
├── requirements.txt
├── PROJECT_PROGRESS.md
└── README.md
```

---

## 四、未通过项的处置方案（需你知晓，暂不影响推进）

### 4.1 MySQL（已解决 ✅）

系统原本未安装 MySQL。**未采用**系统级安装（写入 C 盘、注册 Windows 服务、需管理员权限）。
**实际采用**：MySQL 8.0.28 社区版**便携 zip**，解压到 `D:\mysql_churn`（纯 ASCII 路径），数据目录 `D:\mysql_churn\data`，端口 **3307**。

实测证据：

```
mysqld --version        -> Ver 8.0.28 for Win64 on x86_64 (MySQL Community Server - GPL)
mysqld --initialize-insecure -> exit 0，datadir 生成 mysql/performance_schema/sys
SELECT VERSION(), @@port, @@datadir, @@character_set_server
  -> 8.0.28 | 3307 | D:\mysql_churn\data\ | utf8mb4
```

启停脚本：`scripts/mysql_start.ps1`（含端口就绪轮询）、`scripts/mysql_stop.ps1`（mysqladmin 优雅关闭 + 兜底强杀）。

**踩坑记录（值得写进面试）**：第一次把 MySQL 放在中文目录 `D:\项目制作\...` 下初始化失败，
报 `Can't create directory ... (OS errno 2)` 与 `Can't find error-message file 'share\errmsg.sys'`。
定位为 **my.ini 中的中文路径被 MySQL 按 ANSI 解码成乱码**，改用 ASCII 路径后一次通过。

### 4.2 Power BI Desktop（已解决 ✅）

原判断"安装路径不可改"**是错的，此处更正**：官方安装向导在 Destination Folder 页面提供 **"Change..."** 按钮，
微软文档也公开了 `INSTALLLOCATION` 命令行参数。

实际执行：

```powershell
PBIDesktopSetup_x64.exe -quiet ACCEPT_EULA=1 INSTALLLOCATION="D:\PowerBI"
```

实测结果：

| 检查项 | 结果 |
|---|---|
| 版本 | 2.161.851.0（26.12 版） |
| 安装位置 | `D:\PowerBI`，占用 2,773 MB |
| `C:\Program Files\Microsoft Power BI Desktop` | **不存在**（无 C 盘残留） |
| 注册表卸载项 | `Microsoft Power BI Desktop (x64)` 2.161.851.0 |
| 启动测试 | 进程 PBIDesktop 正常驻留，主窗口初始化成功 |
| 缓存目录 | `%LOCALAPPDATA%\Microsoft\Power BI Desktop` 已做成 Junction → `D:\PowerBI\cache`，实测缓存文件确实写入 D 盘 |

安装包获取路径：`aka.ms` 与微软下载中心页面在本机访问超时，改用 winget 元数据拿到微软 CDN 直链
`https://download.microsoft.com/download/8/8/0/880BCA75-.../PBIDesktopSetup-2026-12_x64.exe`（653,422,296 字节）后下载成功。

### 4.3 关于"所有内容只在 D 盘"

已落实：虚拟环境、pip 缓存（585 MB）、pip 临时目录、原始数据、MySQL 程序与数据（`D:\mysql_churn`）、模型文件、报告全部在 **D 盘**。
唯一无法控制的是**第三方安装包自身的默认路径**（如 Power BI Desktop 强制装 C 盘），届时会单独征询。

---

## 五、下一步

进入阶段二：数据清洗与预处理（`data_cleaning.py`、质量报告、清洗前后对比、原始文件 SHA-256 不变性校验）。
