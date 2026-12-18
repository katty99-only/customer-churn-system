"""生成并执行 notebooks/exploratory_analysis.ipynb。

为什么用脚本生成而不是手写 JSON：
1. 结构可复现，改一处重跑即可；
2. 生成的 notebook 会被 nbconvert 实际执行一次，确保不是"死"文件；
3. 执行结果（表格输出）会写回 ipynb，面试官打开就能看到真实输出。

运行：
    python scripts/build_notebook.py
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import nbformat as nbf

ROOT = Path(__file__).resolve().parents[1]
NB_PATH = ROOT / "notebooks" / "exploratory_analysis.ipynb"


def build() -> None:
    nb = nbf.v4.new_notebook()
    cells = []

    cells.append(nbf.v4.new_markdown_cell(
        "# 客户流失探索性分析（EDA）\n"
        "\n"
        "**数据**：IBM Telco Customer Churn，7,043 个客户 × 21 个原始字段（清洗后 30 列）。\n"
        "\n"
        "**目标**：回答三个问题——流失有多严重？谁在流失？流失和什么有关？\n"
        "\n"
        "> 全部数字来自本 notebook 实际运行结果。数据为截面快照，结论是**关联**，不是因果。\n"
        "\n"
        "配套图表由 `python -m src.analysis.eda` 生成，本 notebook 直接引用并交叉核对关键数字。"
    ))

    cells.append(nbf.v4.new_code_cell(
        "import sys\n"
        "from pathlib import Path\n"
        "\n"
        "import pandas as pd\n"
        "from IPython.display import Image, display\n"
        "\n"
        "ROOT = Path.cwd().parent if Path.cwd().name == 'notebooks' else Path.cwd()\n"
        "sys.path.insert(0, str(ROOT))\n"
        "\n"
        "from src.data.load_data import load_processed\n"
        "\n"
        "pd.set_option('display.unicode.east_asian_width', True)\n"
        "pd.set_option('display.width', 160)\n"
        "\n"
        "df = load_processed()\n"
        "print(f'数据规模：{df.shape[0]:,} 行 × {df.shape[1]} 列')\n"
        "df.head(3)"
    ))

    cells.append(nbf.v4.new_markdown_cell("## 1. 流失有多严重？"))
    cells.append(nbf.v4.new_code_cell(
        "total = len(df)\n"
        "churned = int(df['ChurnFlag'].sum())\n"
        "rate = df['ChurnFlag'].mean()\n"
        "print(f'客户总数：{total:,}')\n"
        "print(f'流失客户：{churned:,}，留存：{total - churned:,}')\n"
        "print(f'流失率：{rate:.2%}')\n"
        "print()\n"
        "print('若把所有客户都预测为“不流失”，准确率为 {:.2%} —— 这就是为什么不能只看 Accuracy。'.format(1 - rate))\n"
        "display(Image(filename=str(ROOT / 'reports/figures/01_overview.png')))"
    ))

    cells.append(nbf.v4.new_markdown_cell(
        "## 2. 谁在流失？\n"
        "按合同、付款、网络服务三个业务维度切分，看流失率的离散程度。"
    ))
    cells.append(nbf.v4.new_code_cell(
        "def churn_rate_by(col):\n"
        "    t = df.groupby(col, observed=True)['ChurnFlag'].agg(['size', 'mean'])\n"
        "    t.columns = ['客户数', '流失率']\n"
        "    t['流失率'] = (t['流失率'] * 100).round(2)\n"
        "    return t.sort_values('流失率', ascending=False)\n"
        "\n"
        "for col in ['Contract', 'PaymentMethod', 'InternetService', 'PaperlessBilling']:\n"
        "    print(f'--- {col} ---')\n"
        "    print(churn_rate_by(col))\n"
        "    print()\n"
        "display(Image(filename=str(ROOT / 'reports/figures/04_contract_payment_service.png')))"
    ))

    cells.append(nbf.v4.new_markdown_cell(
        "## 3. 生命周期与流失\n"
        "`tenure` 是客户在网月数。把连续变量分箱后看流失率，比看均值更有业务意义。"
    ))
    cells.append(nbf.v4.new_code_cell(
        "tmp = df.copy()\n"
        "tmp['tenure_bin'] = pd.cut(tmp['tenure'], bins=[-1, 6, 12, 24, 48, 72],\n"
        "                           labels=['0-6月', '7-12月', '13-24月', '25-48月', '49-72月'])\n"
        "curve = tmp.groupby('tenure_bin', observed=True)['ChurnFlag'].agg(['size', 'mean'])\n"
        "curve.columns = ['客户数', '流失率']\n"
        "curve['流失率'] = (curve['流失率'] * 100).round(2)\n"
        "print(curve)\n"
        "print(f'\\n首年客户流失率是长龄客户的 {curve.iloc[0, 1] / curve.iloc[-1, 1]:.1f} 倍')\n"
        "display(Image(filename=str(ROOT / 'reports/figures/06_lifecycle.png')))"
    ))

    cells.append(nbf.v4.new_markdown_cell(
        "## 4. 谁最值钱？\n"
        "用「累计费用」做价值分层。**注意**：本数据没有交易频次与最近消费时间，\n"
        "所以这不是标准 RFM，而是 M（金额）+ L（生命周期）的简化分层。"
    ))
    cells.append(nbf.v4.new_code_cell(
        "df['value_seg'] = pd.cut(df['TotalCharges'], bins=[-1, 1500, 4000, float('inf')],\n"
        "                         labels=['C-低价值', 'B-中价值', 'A-高价值'])\n"
        "seg = df.groupby('value_seg', observed=True).agg(\n"
        "    客户数=('ChurnFlag', 'size'),\n"
        "    流失率=('ChurnFlag', 'mean'),\n"
        "    平均在网月数=('tenure', 'mean'),\n"
        "    平均月费=('MonthlyCharges', 'mean'),\n"
        "    累计费用=('TotalCharges', 'sum'),\n"
        ")\n"
        "seg['流失率'] = (seg['流失率'] * 100).round(2)\n"
        "seg['收入占比'] = (seg['累计费用'] / seg['累计费用'].sum() * 100).round(2)\n"
        "print(seg.round(2))\n"
        "print()\n"
        "top = seg.loc['A-高价值']\n"
        "print(f\"高价值客户占 {top['客户数'] / len(df):.1%}，贡献 {top['收入占比']:.1f}% 的收入\")\n"
        "display(Image(filename=str(ROOT / 'reports/figures/08_value_segments.png')))"
    ))

    cells.append(nbf.v4.new_markdown_cell(
        "## 5. 相关性速览\n"
        "数值变量与流失标签的 Pearson 相关系数。相关系数只反映线性关联强度，不能当因果。"
    ))
    cells.append(nbf.v4.new_code_cell(
        "num_cols = ['tenure', 'MonthlyCharges', 'TotalCharges', 'ServiceCount',\n"
        "            'ContractMonths', 'SeniorCitizen', 'ChurnFlag']\n"
        "corr = df[num_cols].corr()['ChurnFlag'].drop('ChurnFlag').sort_values()\n"
        "print(corr.round(3))\n"
        "display(Image(filename=str(ROOT / 'reports/figures/11_correlation.png')))"
    ))

    cells.append(nbf.v4.new_markdown_cell(
        "## 6. 结论\n"
        "1. 整体流失率 26.54%，约 4 个客户流失 1 个，属于需要重点干预的水平。\n"
        "2. **合同类型是最强的单一维度**：月付合同流失率 42.7%，两年合同仅 2.8%。\n"
        "3. **付款方式**：电子支票 45.3%，自动扣款约 16%，差近 3 倍。\n"
        "4. **网络类型**：光纤 41.9%，DSL 19.0%，无网络 7.4%——光纤客户付费高但满意度可能不佳，需重点排查。\n"
        "5. **生命周期**：0-6 个月客户流失率最高，随在网时长单调下降。\n"
        "6. **价值分层**：高价值客户（23.4%）贡献 60% 收入，流失率反而最低（14.8%）；\n"
        "   低价值客户流失率最高（33.8%），但他们贡献的收入只有 12.4%。\n"
        "   → 挽留资源应优先保高价值客户，低价值客户更适合低成本自助化运营。\n"
        "\n"
        "**局限**：以上均为观测数据上的相关性；数据无时间序列、无实验分组，不能推出因果，也不能据此宣称某策略有效。"
    ))

    nb["cells"] = cells
    nb["metadata"] = {
        "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
        "language_info": {"name": "python", "version": "3.11.5"},
    }
    NB_PATH.parent.mkdir(parents=True, exist_ok=True)
    nbf.write(nb, str(NB_PATH))
    print(f"[OK] 已生成 {NB_PATH}")


def execute() -> None:
    cmd = [
        sys.executable, "-m", "nbconvert", "--to", "notebook", "--execute",
        "--inplace", "--ExecutePreprocessor.timeout=300", str(NB_PATH),
    ]
    res = subprocess.run(cmd, cwd=str(ROOT), capture_output=True, text=True)
    print(res.stdout[-2000:])
    if res.returncode != 0:
        print("[FAIL] 执行失败：")
        print(res.stderr[-4000:])
        raise SystemExit(1)
    print("[OK] Notebook 已实际执行，输出已写回")


if __name__ == "__main__":
    build()
    execute()
