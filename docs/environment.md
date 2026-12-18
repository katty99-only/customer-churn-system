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
| MySQL | 8.0.28 便携版（阶段三启用，端口 3307） |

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

## 三、C 盘零写入策略对照表

| 组件 | 系统默认位置 | 本项目位置 |
|---|---|---|
| 虚拟环境 | `%USERPROFILE%` | `D:\...\.venv` |
| pip 下载缓存 | `%LOCALAPPDATA%\pip\Cache` | `D:\...\.cache\pip`（585 MB） |
| pip 构建临时目录 | `%TEMP%` | `D:\...\.cache\tmp` |
| 原始/清洗数据 | — | `D:\...\data` |
| 模型文件 | — | `D:\...\models` |
| MySQL 程序 + 数据 | `C:\Program Files\MySQL` | `D:\...\.tools\mysql-8.0.28` + `D:\...\data\mysql_data` |
| 图表 / 报告 | — | `D:\...\reports` |

---

## 四、常见问题

**Q：pandas 装不上 / 版本冲突？**
本项目固定 `numpy==1.26.4` + `pandas==2.2.3`，已被 shap、scikit-learn 同时兼容。若自行升级 numpy 到 2.x，shap 可能报错。

**Q：matplotlib 中文乱码？**
项目统一在绘图模块设置 `plt.rcParams['font.sans-serif'] = ['Microsoft YaHei']`、`axes.unicode_minus = False`。若换机器无该字体，改为 `SimHei`。

**Q：MySQL 端口冲突？**
便携版使用 3307，不占用默认 3306。启停脚本在 `scripts/mysql_start.ps1` / `mysql_stop.ps1`（阶段三生成）。
