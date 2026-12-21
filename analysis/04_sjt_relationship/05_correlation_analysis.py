from pathlib import Path
import pandas as pd
from scipy.stats import pearsonr, spearmanr
from statsmodels.stats.multitest import multipletests

# 路径配置
ROOT = Path(__file__).resolve().parents[2]
DATA_PATH = ROOT / "data/processed/cleaned_responses.csv"
OUTPUT_DIR = Path(__file__).resolve().parent / "results"
OUTPUT_DIR.mkdir(exist_ok=True)

df = pd.read_csv(DATA_PATH)

# SJT总分
y = df["sjt_total"]
results = []

for dimension in ["D1", "D2", "D3"]:
    x = df[dimension]

    # Pearson相关
    r, p_r = pearsonr(x, y)

    # Spearman相关
    rho, p_rho = spearmanr(x, y)

    results.append({
        "维度": dimension,
        "样本量": len(x),
        "Pearson_r": r,
        "Pearson_p": p_r,
        "Spearman_rho": rho,
        "Spearman_p": p_rho
    })

results = pd.DataFrame(results)

# Holm多重检验校正
for method in ["Pearson", "Spearman"]:
    results[f"{method}_校正p值"] = multipletests(
        results[f"{method}_p"],
        method="holm"
    )[1]

results.to_csv(
    OUTPUT_DIR / "correlation_analysis.csv",
    index=False,
    encoding="utf-8-sig"
)

print(results.round(4).to_string(index=False))