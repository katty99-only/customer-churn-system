"""生成并执行 notebooks/churn_prediction.ipynb（阶段五交付物）。

与 build_notebook.py 同一思路：脚本生成 → nbconvert 实际执行 → 输出写回。
内容重点：
1. 单客户打分（高风险 / 低风险对照）
2. 全量 7,043 人批量打分 → 输出 Top200 风险名单 CSV
3. 风险分层与业务口径
4. 单客户 SHAP 局部解释

运行：python scripts/build_prediction_notebook.py
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import nbformat as nbf

ROOT = Path(__file__).resolve().parents[1]
NB_PATH = ROOT / "notebooks" / "churn_prediction.ipynb"


def build() -> None:
    nb = nbf.v4.new_notebook()
    cells = []

    cells.append(nbf.v4.new_markdown_cell(
        "# 客户流失预测：模型使用与业务落地\n"
        "\n"
        "本 notebook 演示训练好的 `models/churn_model.pkl` 怎么用：\n"
        "\n"
        "1. 单客户打分（输入原始字段，输出流失概率与风险等级）\n"
        "2. 全量批量打分，导出可直接交给运营的 Top200 风险名单\n"
        "3. 风险分层与收入敞口\n"
        "4. 单个客户为什么被判高风险（SHAP 局部解释）\n"
        "\n"
        "> 模型是完整 Pipeline（预处理 + 分类器），**直接喂原始字段即可**，不需要手工做独热编码。"
    ))

    cells.append(nbf.v4.new_code_cell(
        "import json\n"
        "import sys\n"
        "from pathlib import Path\n"
        "\n"
        "import joblib\n"
        "import pandas as pd\n"
        "\n"
        "ROOT = Path.cwd().parent if Path.cwd().name == 'notebooks' else Path.cwd()\n"
        "sys.path.insert(0, str(ROOT))\n"
        "\n"
        "from src.data.load_data import load_processed\n"
        "\n"
        "pd.set_option('display.unicode.east_asian_width', True)\n"
        "pd.set_option('display.width', 170)\n"
        "\n"
        "model = joblib.load(ROOT / 'models' / 'churn_model.pkl')\n"
        "meta = json.loads((ROOT / 'models' / 'model_meta.json').read_text(encoding='utf-8'))\n"
        "FEATURES, THR = meta['features'], meta['threshold']\n"
        "print(f\"模型：{meta['model_name']}　判定阈值：{THR:.3f}　入模特征：{len(FEATURES)} 个\")"
    ))

    cells.append(nbf.v4.new_markdown_cell(
        "## 1. 单客户打分\n"
        "\n"
        "构造两个典型客户：一个是「月付 + 光纤 + 无技术支持 + 刚入网」的高危画像，"
        "一个是「两年合约 + 长期在网 + 有技术支持」的低危画像。"
    ))

    cells.append(nbf.v4.new_code_cell(
        "high_risk = {\n"
        "    'gender': 'Female', 'SeniorCitizen': 0, 'Partner': 'No', 'Dependents': 'No',\n"
        "    'tenure': 2, 'PhoneService': 'Yes', 'MultipleLines': 'No',\n"
        "    'InternetService': 'Fiber optic', 'OnlineSecurity': 'No', 'OnlineBackup': 'No',\n"
        "    'DeviceProtection': 'No', 'TechSupport': 'No', 'StreamingTV': 'Yes', 'StreamingMovies': 'No',\n"
        "    'Contract': 'Month-to-month', 'PaperlessBilling': 'Yes', 'PaymentMethod': 'Electronic check',\n"
        "    'MonthlyCharges': 95.5, 'TotalCharges': 191.0, 'ServiceCount': 3, 'HasInternet': 1,\n"
        "}\n"
        "low_risk = {\n"
        "    'gender': 'Male', 'SeniorCitizen': 0, 'Partner': 'Yes', 'Dependents': 'Yes',\n"
        "    'tenure': 62, 'PhoneService': 'Yes', 'MultipleLines': 'Yes',\n"
        "    'InternetService': 'DSL', 'OnlineSecurity': 'Yes', 'OnlineBackup': 'Yes',\n"
        "    'DeviceProtection': 'Yes', 'TechSupport': 'Yes', 'StreamingTV': 'No', 'StreamingMovies': 'No',\n"
        "    'Contract': 'Two year', 'PaperlessBilling': 'No', 'PaymentMethod': 'Credit card (automatic)',\n"
        "    'MonthlyCharges': 58.4, 'TotalCharges': 3620.8, 'ServiceCount': 5, 'HasInternet': 1,\n"
        "}\n"
        "\n"
        "samples = pd.DataFrame([high_risk, low_risk], index=['高危画像', '低危画像'])[FEATURES]\n"
        "proba = model.predict_proba(samples)[:, 1]\n"
        "\n"
        "def band(p):\n"
        "    if p >= 0.6: return '高风险'\n"
        "    if p >= THR: return '中风险'\n"
        "    return '低风险'\n"
        "\n"
        "out = pd.DataFrame({'流失概率': proba.round(4), '风险等级': [band(p) for p in proba],\n"
        "                    '是否建议触达': ['是' if p >= THR else '否' for p in proba]})\n"
        "out"
    ))

    cells.append(nbf.v4.new_markdown_cell(
        "## 2. 全量批量打分\n"
        "\n"
        "生产上真正的用法：每晚对全量客户跑一遍，输出风险分与名单。"
    ))

    cells.append(nbf.v4.new_code_cell(
        "df = load_processed()\n"
        "df['ChurnProbability'] = model.predict_proba(df[FEATURES])[:, 1]\n"
        "df['RiskBand'] = pd.cut(df['ChurnProbability'], bins=[-0.01, THR, 0.6, 1.0],\n"
        "                        labels=['低风险', '中风险', '高风险'])\n"
        "\n"
        "summary = df.groupby('RiskBand', observed=True).agg(\n"
        "    客户数=('customerID', 'size'),\n"
        "    实际流失率=('ChurnFlag', 'mean'),\n"
        "    月费池=('MonthlyCharges', 'sum'),\n"
        ")\n"
        "summary['客户占比'] = summary['客户数'] / len(df)\n"
        "summary['月费占比'] = summary['月费池'] / df['MonthlyCharges'].sum()\n"
        "summary[['客户数', '客户占比', '实际流失率', '月费池', '月费占比']].style.format({\n"
        "    '客户占比': '{:.1%}', '实际流失率': '{:.1%}', '月费池': '{:,.0f}', '月费占比': '{:.1%}'})"
    ))

    cells.append(nbf.v4.new_code_cell(
        "top = (df.sort_values('ChurnProbability', ascending=False)\n"
        "         .loc[:, ['customerID', 'tenure', 'Contract', 'InternetService', 'PaymentMethod',\n"
        "                  'MonthlyCharges', 'ChurnProbability', 'RiskBand', 'ChurnFlag']]\n"
        "         .head(200))\n"
        "top['触达优先级'] = range(1, len(top) + 1)\n"
        "\n"
        "# 导出给运营的名单（含真实标签仅供复盘，实际投放时该列不存在）\n"
        "export = top.copy()\n"
        "export.to_csv(ROOT / 'reports' / 'top200_risk_customers.csv', index=False, encoding='utf-8-sig')\n"
        "\n"
        "print(f'Top200 名单真实流失率：{top[\"ChurnFlag\"].mean():.2%}（全量基准 {df[\"ChurnFlag\"].mean():.2%}）')\n"
        "print(f'Top200 月费合计：{top[\"MonthlyCharges\"].sum():,.2f}')\n"
        "top.head(10)"
    ))

    cells.append(nbf.v4.new_markdown_cell(
        "## 3. 单个客户的判定依据（SHAP 局部解释）\n"
        "\n"
        "运营最常问的一句话是「为什么把他排第一」。下面把高危画像客户的每个特征贡献拆开："
        "红色向右=推高流失，蓝色向左=拉低流失。"
    ))

    cells.append(nbf.v4.new_code_cell(
        "import numpy as np\n"
        "import shap\n"
        "import matplotlib.pyplot as plt\n"
        "\n"
        "from src.analysis.style import set_style\n"
        "\n"
        "set_style()\n"
        "pre, clf = model.named_steps['preprocessor'], model.named_steps['classifier']\n"
        "names = list(pre.get_feature_names_out())\n"
        "row = samples.iloc[[0]]\n"
        "sv = shap.TreeExplainer(clf).shap_values(pre.transform(row))\n"
        "sv = sv[1] if isinstance(sv, list) else sv\n"
        "contrib = pd.Series(sv[0], index=names).sort_values()\n"
        "top_contrib = pd.concat([contrib.head(6), contrib.tail(6)])\n"
        "\n"
        "fig, ax = plt.subplots(figsize=(8.6, 5.2))\n"
        "colors = ['#D64545' if v > 0 else '#4C6E91' for v in top_contrib.values]\n"
        "ax.barh(top_contrib.index, top_contrib.values, color=colors)\n"
        "ax.axvline(0, color='#888888', lw=1)\n"
        "ax.set_xlabel('SHAP 值（对流失概率对数的贡献）')\n"
        "ax.set_title(f'高危画像客户：概率 {proba[0]:.1%}，主要推手与阻力')\n"
        "fig.tight_layout()\n"
        "fig.savefig(ROOT / 'reports' / 'figures' / '17_shap_local.png')\n"
        "plt.close(fig)\n"
        "\n"
        "from IPython.display import Image, display\n"
        "display(Image(filename=str(ROOT / 'reports' / 'figures' / '17_shap_local.png')))"
    ))

    cells.append(nbf.v4.new_markdown_cell(
        "## 4. 结论与落地建议\n"
        "\n"
        "- 模型输出的是**排序**，运营按概率从高到低打，比按规则拍脑袋更省人力；\n"
        "- 阈值可调：人力紧张就只打「高风险」档，KPI 导向召回就下调阈值（见 `reports/model_metrics.csv`）；\n"
        "- 单一客户解释用 SHAP 局部值，能直接回答客服/运营的「为什么是他」；\n"
        "- 名单每晚重算，用上一周期的实际流失回填标签做监控，AUC 掉 5% 以上就该重训。"
    ))

    nb["cells"] = cells
    nb.metadata["kernelspec"] = {"display_name": "Python 3", "language": "python", "name": "python3"}
    NB_PATH.parent.mkdir(parents=True, exist_ok=True)
    nbf.write(nb, str(NB_PATH))
    print(f"[OK] 已生成 {NB_PATH}")


def execute() -> None:
    cmd = [
        sys.executable, "-m", "nbconvert", "--to", "notebook", "--execute", "--inplace",
        "--ExecutePreprocessor.timeout=600", str(NB_PATH),
    ]
    subprocess.run(cmd, check=True, cwd=str(ROOT))
    print("[OK] notebook 已实际执行，输出已写回")


if __name__ == "__main__":
    build()
    execute()
