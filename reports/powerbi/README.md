# Power BI 交付物状态（阶段六：已完成）

这个目录放 Power BI 看板的**四页实拍证据**与 PDF 导出。阶段六原标「部分完成」，2026-12-18 通过 PBIP 文本工程路线做成真正的 4 页看板，现已改为「完成」。

## 交付物清单

| 文件 | 大小 | 说明 |
| --- | --- | --- |
| `powerbi/churn_dashboard.pbix` | 413,834 B | 正式看板，Power BI 打开显示「第 4 页(共 4 页)」 |
| `powerbi/churn_dashboard_4pages.pbit` | 43,665 B | 无数据模板，打开后从 `data/processed/churn_clean.csv` 取数 |
| `powerbi/pbip/` | — | PBIP 文本工程（PBIR + TMDL），由 `scripts/build_pbip.py` 生成，可 git diff |
| `reports/powerbi/churn_dashboard_4pages.pdf` | 801,013 B | 4 页 PDF 导出（页面无信息栏污染） |
| `reports/powerbi/page1_01_总览.png` ~ `page4_04_行动建议.png` | 各 178–250 KB | 3075×1763，150 dpi 由 PDF 渲染 |

旧文件 `page1_当前状态_20261218.png`（单页 4 卡时期）保留作对照；`churn_dashboard_v1_4cards.pbix` 是单页版备份。

## 四页结构（1920×1080，33 个视觉对象）

| 页 | 标题 | 内容 |
| --- | --- | --- |
| 1 | 客户流失总览 | 6 张 KPI 卡（7,043 / 1,869 / 26.5% / 456,117 / 139,131 / 64.76）+ 5 张流失率条形图（合同、付款方式、网络服务、在网时长分箱、月费区间） |
| 2 | 结构与交叉 | 付款方式×合同、网络服务×合同的系列条形图 + 订阅服务数量、技术支持的流失率 |
| 3 | 价值分层 | 6 张 KPI 卡（A 1,648 / A 流失率 14.7% / A 累计消费占比 59.9% / B 1,723 / C 3,672 / A 月费占比 34.1%）+ 分层流失率、平均在网月数、ARPU、流失月费、累计消费额 |
| 4 | 行动建议 | 6 条行动文案 + 合同类型、分层两组的流失月费敞口条形图 |

## 怎么复现

```powershell
# 1) 重新生成 PBIP（改内容改 scripts/build_pbip.py 的 MEASURES / PAGES）
python -m scripts.build_pbip --report

# 2) 手工三步（Power BI 自带能力，无法脚本化）
#    打开 powerbi/pbip/churn_dashboard.pbip → 首次提示「刷新计算列」点「立即刷新」
#    → 文件-导出-Power BI 模板(.pbit) → 存为 powerbi/churn_dashboard_4pages.pbit
#    → 关闭后重开 pbit → 文件-另存为 → 保存复制到 powerbi/ → 文件名 churn_dashboard.pbix

# 3) 导出证据
#    打开 pbix → 文件-导出-导出为 PDF → 复制到 reports/powerbi/churn_dashboard_4pages.pdf
python -c "import pymupdf;d=pymupdf.open(r'reports/powerbi/churn_dashboard_4pages.pdf');[p.get_pixmap(dpi=150).save(rf'reports/powerbi/page{i+1}.png') for i,p in enumerate(d)]"
```

## 为什么必须走 PBIP，而不是改 pbix

两条路都实测过：

1. **离线改 pbix 行不通**：解压后 `Report/definition/**` 是纯 JSON（PBIR），但整包有内容级校验。四个探针（原样重打包 / 加 3 个空格 / 等长度改名 / 换投影）里，只有原样重打包能开，其余打开都是「无标题」空白报表——所以任何离线内容改动都会被静默丢弃。
2. **PBIP 没有签名**：Power BI 的「另存为」能导出 PBIP 工程（`.Report` + `.SemanticModel`，PBIR JSON + TMDL 全为文本），脚本生成内容后重新打开完全正常。改完再「导出 pbit → 重开 → 另存为 pbix」就能落回正式 pbix。

踩过的坑（写在这里省下一次重走）：

- TMDL 不支持 `//` 注释；表级 `lineageTag` 必须紧跟 `table` 行，否则报 `InvalidLineType` / `Invalid indentation`。
- 卡片数字会被自动缩写（7 千 / 456 千）→ 增加 `FORMAT(...,"#,##0")` 文本度量供卡片使用。
- 新版 `cardVisual` 藏不掉字段名小标签 → 用经典 `card` + Values 角色 + `categoryLabels: show=false`。
- `tableEx` 只渲染出第一列，原因未查明 → 本看板全部改用 `barChart`。
- 保存对话框里用 UIA 匹配 `*pbix*` 会命中文件行、污染文件名 → 只用 AutomationId=1001 的编辑框写短文件名。

## 自动校验

`python -m scripts.verify_all` 的产物体检含「Power BI 看板」一项：校验 PBIP 为 4 页、视觉对象 ≥25 个、含 `流失率 / 月度收入 / A层流失率` 度量、视觉对象实际引用 ≥10 条度量、pbix 存在且 >400 KB。`tests/test_07_doc_consistency.py` 另有 3 条用例守同一批文件（页数/每页视觉对象数、度量能否在 TMDL 解析、pbix+pbit+PDF+4 张 PNG 齐备）。
