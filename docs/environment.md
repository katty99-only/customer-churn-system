# 环境搭建说明（Environment Setup）

本项目所有环境组件均位于 `D:\项目制作\customer-churn-system` 内，**不写入 C 盘、不修改系统级配置**。

---

## 一、环境基线

| 项 | 值 |
|---|---|
| 操作系统 | Windows（本地 PC） |
| Python | 3.11.5（来源：`D:\anaconda3\python.exe`） |
| 虚拟环境路径 | `D:\项目制作\customer-churn-system\.venv` |
| 依赖清单 | `requirements.txt`（全部固定版本） |
| MySQL | 8.0.28 社区版便携包，位于 `D:\mysql_churn`，端口 3307 |

---

## 二、从零复现步骤

### 1. 创建虚拟环境

```powershell
cd D:\项目制作\customer-churn-system
& "D:\anaconda3\python.exe" -m venv .venv
```

### 2. 把缓存与临时目录重定向到 D 盘（关键，防止 C 盘膨胀）

```powershell
New-Item -ItemType Directory -Force -Path ".\.cache\pip", ".\.cache\tmp" | Out-Null
$env:PIP_CACHE_DIR = "$PWD\.cache\pip"
$env:TMP  = "$PWD\.cache\tmp"
$env:TEMP = "$PWD\.cache\tmp"
```

### 3. 安装依赖

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt `
    --cache-dir ".\.cache\pip" -i https://pypi.tuna.tsinghua.edu.cn/simple
```

### 4. 验证安装

```powershell
.\.venv\Scripts\python.exe -c "import pandas,sklearn,matplotlib,seaborn,streamlit; print('OK')"
```

### 5. 获取原始数据

```powershell
$url = "https://raw.githubusercontent.com/IBM/telco-customer-churn-on-icp4d/master/data/Telco-Customer-Churn.csv"
Invoke-WebRequest -Uri $url -OutFile "data\raw\Telco-Customer-Churn.csv" -UseBasicParsing
Get-FileHash "data\raw\Telco-Customer-Churn.csv" -Algorithm SHA256
# 期望：16320C9C1EC72448DB59AA0A26A0B95401046BEF5D02FD3AEB906448E3055E91
```

### 6. 跑数据体检

```powershell
.\.venv\Scripts\python.exe scripts\00_inspect_raw.py
```

---

## 三、MySQL 便携实例（本项目专用）

系统未安装 MySQL，本项目使用官方社区版 zip 包，解压即用，**不注册 Windows 服务、不写 C 盘**。

| 项 | 值 |
|---|---|
| 版本 | MySQL Community Server 8.0.28 (Win64 x86_64) |
| 安装目录 | `D:\mysql_churn`（**必须 ASCII 路径**，见下方踩坑） |
| 数据目录 | `D:\mysql_churn\data` |
| 端口 | 3307（避开默认 3306） |
| 字符集 | utf8mb4 / utf8mb4_general_ci |
| 配置文件 | `D:\mysql_churn\my.ini` |
| 下载来源 | `https://mirrors.huaweicloud.com/mysql/Downloads/MySQL-8.0/mysql-8.0.28-winx64.zip`（211.7 MB） |
| zip SHA-256 | `CB207AFB33E2BBFE9535BA78FA9A1A3CCCD11156F73864A5DB0BE8DCC2DBB1BC` |

### 首次初始化（只需一次）

```powershell
& "D:\mysql_churn\bin\mysqld.exe" "--defaults-file=D:\mysql_churn\my.ini" --initialize-insecure --console
```

### 日常启停

```powershell
powershell -ExecutionPolicy Bypass -File scripts\mysql_start.ps1   # 启动并等待端口就绪
powershell -ExecutionPolicy Bypass -File scripts\mysql_stop.ps1    # mysqladmin 优雅关闭
```

### 连接

```powershell
& "D:\mysql_churn\bin\mysql.exe" -u root -P 3307 -h 127.0.0.1 --protocol=TCP -e "SHOW DATABASES;"
# 或任意 GUI 工具：host=127.0.0.1  port=3307  user=root（初始无密码，阶段三会建专用账号）
```

### 踩坑：中文路径会导致初始化失败

第一次把 MySQL 解压到 `D:\项目制作\customer-churn-system\.tools\mysql`，初始化报：

```
[ERROR] Can't create directory '...\data\mysql_data\' (OS errno 2 - No such file or directory)
[ERROR] Can't find error-message file '...\mysql\share\errmsg.sys'
```

原因：`my.ini` 里的中文路径被 MySQL 按系统 ANSI 编码解码成乱码，导致路径不存在、语言包也定位失败。
**解决方案：MySQL 相关路径一律使用纯 ASCII 字符**（`D:\mysql_churn`），项目其余部分仍用中文目录名。

---

## 四、Power BI Desktop（安装到 D 盘）

官方安装器支持通过 `INSTALLLOCATION` 参数指定路径（图形向导里对应 Destination Folder 页的 "Change..." 按钮）。

```powershell
PBIDesktopSetup_x64.exe -quiet ACCEPT_EULA=1 INSTALLLOCATION="D:\PowerBI"
```

| 项 | 值 |
|---|---|
| 版本 | 2.161.851.0 |
| 安装目录 | `D:\PowerBI`（2.77 GB） |
| 主程序 | `D:\PowerBI\bin\PBIDesktop.exe` |
| 缓存重定向 | `%LOCALAPPDATA%\Microsoft\Power BI Desktop` → Junction → `D:\PowerBI\cache` |

> 注意：**程序可以装 D 盘，但缓存默认写 C 盘**。必须手动做目录联接，否则用久了 C 盘会慢慢涨。
> 查看当前联接：`(Get-Item "$env:LOCALAPPDATA\Microsoft\Power BI Desktop" -Force).Target`

---

## 五、C 盘零写入策略对照表

| 组件 | 系统默认位置 | 本项目位置 |
|---|---|---|
| 虚拟环境 | `%USERPROFILE%` | `D:\...\.venv` |
| pip 下载缓存 | `%LOCALAPPDATA%\pip\Cache` | `D:\...\.cache\pip`（585 MB） |
| pip 构建临时目录 | `%TEMP%` | `D:\...\.cache\tmp` |
| 原始/清洗数据 | — | `D:\...\data` |
| 模型文件 | — | `D:\...\models` |
| MySQL 程序 + 数据 | `C:\Program Files\MySQL` | `D:\mysql_churn`（ASCII 路径，端口 3307，不注册服务） |
| 图表 / 报告 | — | `D:\...\reports` |

---

## 四、常见问题

**Q：pandas 装不上 / 版本冲突？**
本项目固定 `numpy==1.26.4` + `pandas==2.2.3`，已被 shap、scikit-learn 同时兼容。若自行升级 numpy 到 2.x，shap 可能报错。

**Q：matplotlib 中文乱码？**
项目统一在绘图模块设置 `plt.rcParams['font.sans-serif'] = ['Microsoft YaHei']`、`axes.unicode_minus = False`。若换机器无该字体，改为 `SimHei`。

**Q：MySQL 端口冲突？**
便携版使用 3307，不占用默认 3306。启停脚本在 `scripts/mysql_start.ps1` / `mysql_stop.ps1`（阶段三生成）。
