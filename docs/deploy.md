# 部署说明（四种跑法）

> 目标：别人拿到仓库能一键跑起来，面试时能直接给链接。
> 原则：本机**实测过**的写「已验证」，没跑通的写「未验证」，不靠推测填坑。

| 方式 | 适用场景 | 本机状态 |
| --- | --- | --- |
| A. 本地 `.venv` + `streamlit run` | 自己开发、面试现场演示 | ✅ 已验证（7 页、60 条测试） |
| B. Docker 镜像 | 交给别人部署、上云主机 | ⚠️ 文件齐全，**本机无 Docker，未实跑** |
| C. Streamlit Community Cloud | 要一个长期公开链接 | ⚠️ 需你的 GitHub 账号授权，仓库已具备条件 |
| D. cloudflared 临时隧道 | 现在就要一个能发给别人的链接 | ✅ 已验证（见下） |

---

## A. 本地跑（已验证）

```powershell
# 1) 起 MySQL（可选；不起也能跑，应用会自动退到 CSV）
scripts\mysql_start.ps1

# 2) 起应用
scripts\start_app.ps1 -NoBrowser
# 打开 http://localhost:8501 ，健康检查 http://localhost:8501/_stcore/health 返回 ok
```

依赖装法（干净机器）：

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r deploy\requirements-lock.txt
.\.venv\Scripts\python.exe -m pip install pytest   # 只跑测试才需要
```

实测记录：Python 3.11.5；`streamlit 1.40.1 / pandas 2.2.3 / numpy 1.26.4 / scikit-learn 1.5.2 / shap 0.46.0`；
七页渲染 + 批量打分 + 名单导出全部通过。

---

## B. Docker（文件齐全，本机未验证）

```powershell
docker build -t churn-app:latest .
docker run --rm -p 8501:8501 churn-app:latest
# 或
docker compose up -d --build
```

镜像里做了什么：

- 基础镜像 `python:3.11-slim`；装 `libgomp1`（scikit-learn 的 OpenMP 运行时）和 `fonts-noto-cjk`（不然 matplotlib 中文变方块）。
- 只用 `deploy/requirements-lock.txt` 里的锁版本，不用 `pip install streamlit` 这种漂移写法。
- 默认不连数据库，走 `data/processed/churn_clean.csv` + `models/churn_model.pkl`（这两个文件已入库，镜像里必须有）。
- `HEALTHCHECK` 打 `/_stcore/health`；`--server.fileWatcherType=none` 关掉热重载，省内存。
- `.dockerignore` 把 `.venv`、`data/raw`、`powerbi`、演示中间产物挡在外面。

> **没验证的原因**：这台机器没装 Docker Desktop。命令和文件按标准写法给到位，但「构建成功」这句话我不能替你保证；
> 你装完 Docker 跑一次 `docker build` 就知道，失败大概率是网络拉包或中文字体源，改 `Dockerfile` 顶部两行即可。

---

## C. Streamlit Community Cloud（长期公开链接）

前置：仓库推到 GitHub（公开），且**包含** `data/processed/churn_clean.csv` 与 `models/churn_model.pkl`。

```bash
git remote add origin https://github.com/<你的账号>/customer-churn-system.git
git push -u origin master
```

然后：

1. 打开 https://share.streamlit.io → New app → 选仓库与分支。
2. **Main file path** 填 `src/app/app.py`（不是根目录的 `app.py`，本项目入口在 `src/app/`）。
3. Python 版本选 3.11；`requirements` 默认读根目录，可在 Advanced settings 里改指向 `deploy/requirements-lock.txt`
   （或把该文件复制成根目录 `requirements.txt`，云平台只认这个文件名）。
4. 不需要配 secrets——应用不读任何密钥；MySQL 连不上会自动退 CSV，这是设计好的兜底。
5. 首次构建 3~6 分钟（shap 有编译依赖，慢是正常的）。

> 这一步需要**你的** GitHub 账号授权，我无法代做。仓库侧我已把两处阻塞清掉了：
> 数据与模型已入库（否则云端 clone 下来没有 CSV，页面全是空图）、依赖已锁版本。

---

## D. cloudflared 临时隧道（已验证，给的是一个「现在就能发」的链接）

```powershell
# 应用先起来
scripts\start_app.ps1 -NoBrowser
# 另开一个窗口
scripts\start_tunnel.ps1 -Download
```

输出里会有一行 `https://xxxx-xxxx.trycloudflare.com`，把它发给别人即可访问。

性质说明（别误解）：

- 地址是**随机生成 + 临时**的，隧道进程一关就失效；换一次就换一个新域名。
- 流量经 Cloudflare 边缘转发到你本机 8501，**你电脑关机/休眠就断**。
- 适合「面试前 10 分钟发给对方」，不适合长期挂。

本机实测：隧道进程启动后 `/`（首页）与 `/_stcore/health` 均可经公网地址访问，页面七页可点。

---

## 数据与模型从哪来

`data/processed/churn_clean.csv`（1,331,229 B）与 `models/churn_model.pkl`（378,306 B）是**派生文件**，
由下面两条命令从原始 CSV 重建，结果确定（随机种子固定）：

```powershell
python -m src.data.clean          # 原始 21 列 → 清洗后 7,043 × 30
python -m src.model.train         # 8 组配置 CV 内选型，测试集只评一次
```

之所以入库：云端/容器里没有原始数据，也没有 MySQL，只带代码是跑不起来的。
原始 `data/raw/*.csv` 仍不入库（只读留存，本地校验 SHA-256 用）。

---

## 验收清单（部署后逐条打勾）

```powershell
python -m pytest tests -q -p no:warnings        # 60 条全绿
python scripts\smoke_test_app.py                 # 8/8
python -m scripts.verify_all                     # 四关，出 verification_report.md
Invoke-WebRequest http://localhost:8501/_stcore/health   # ok
```

---

## 已知限制（不掩饰）

1. Docker 镜像**未在本机构建验证**（无 Docker），只保证文件与命令是标准写法。
2. Streamlit Cloud 的公开仓库意味着代码与数据公开；这是公开数据集（IBM Telco），可以公开，但**别把真实客户数据**塞进来。
3. 应用是「离线打分」形态：模型不重训、无特征实时化、无监控告警；换成生产要补这三块。
4. 隧道方式没有鉴权，知道链接的人都能看；只用于演示，不放任何私密数据。
5. 并发能力有限：Streamlit 单进程，多人同时批量打分 7,043 行会排队（单次全量打分约 12 秒）。
