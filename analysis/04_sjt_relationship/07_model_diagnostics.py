from pathlib import Path
import numpy as np
import pandas as pd
import statsmodels.api as sm

ROOT = Path(__file__).resolve().parents[2]
DATA_PATH = ROOT / "data/processed/cleaned_responses.csv"
OUTPUT_DIR = Path(__file__).resolve().parent / "results"
OUTPUT_DIR.mkdir(exist_ok=True)

df = pd.read_csv(DATA_PATH)

variables = ["D1", "D2", "D3"]
X = df[variables]
X = (X - X.mean()) / X.std()
y = df["sjt_total"]

# 构造五个累积分界点对应的二分结果
parts = []

for k in range(5):
    part = X.copy()
    part["id"] = np.arange(len(df))
    part["cutoff"] = k
    part["response"] = (y > k).astype(int)
    parts.append(part)

long = pd.concat(parts, ignore_index=True)

# 为不同分界点设置截距和交互项
formula = (
    "response ~ C(cutoff) * (D1 + D2 + D3)"
)

# 使用GEE处理同一被试的重复二分结果
model = sm.GEE.from_formula(
    formula,
    groups="id",
    data=long,
    family=sm.families.Binomial()
)

fit = model.fit()

# 联合检验所有分界点与自变量的交互项
terms = [name for name in fit.params.index if ":" in name]

R = np.zeros((len(terms), len(fit.params)))

for i, name in enumerate(terms):
    R[i, fit.params.index.get_loc(name)] = 1

test = fit.wald_test(R, scalar=True)

results = pd.DataFrame({
    "Wald统计量": [float(test.statistic)],
    "自由度": [len(terms)],
    "p值": [float(test.pvalue)],
    "是否收敛": [fit.converged]
})

results.to_csv(
    OUTPUT_DIR / "proportional_odds_test.csv",
    index=False,
    encoding="utf-8-sig"
)

print(results.round(4).to_string(index=False))