
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.stats import chi2

ROOT = Path(__file__).resolve().parents[2]
OUTPUT = Path(__file__).resolve().parent / "output"

df = pd.read_csv(ROOT / "data/processed/cleaned_responses.csv")
n = len(df)

pearson = pd.read_csv(
    OUTPUT / "01_pearson_matrix.csv", index_col=0
)

polychoric = pd.read_csv(
    OUTPUT / "01_polychoric_matrix.csv", index_col=0
)


# 1. KMO与各题MSA
def calculate_kmo(R):
    R = np.asarray(R, dtype=float)

    # 根据相关矩阵的逆计算偏相关矩阵
    R_inv = np.linalg.inv(R)
    d = np.sqrt(np.diag(R_inv))

    partial = -R_inv / np.outer(d, d)

    r_squared = R ** 2
    p_squared = partial ** 2

    # 排除对角线
    np.fill_diagonal(r_squared, 0)
    np.fill_diagonal(p_squared, 0)

    # 各题MSA
    msa = r_squared.sum(axis=0) / (
        r_squared.sum(axis=0) +
        p_squared.sum(axis=0)
    )

    # 总体KMO
    kmo = r_squared.sum() / (
        r_squared.sum() + p_squared.sum()
    )

    return kmo, msa


# 2. Bartlett球形检验
def bartlett_test(R, n):
    k = R.shape[0]
    sign, logdet = np.linalg.slogdet(R)

    if sign <= 0:
        raise ValueError("相关矩阵必须正定")

    statistic = -(n - 1 - (2 * k + 5) / 6) * logdet

    df = k * (k - 1) // 2
    p_value = chi2.sf(statistic, df)

    return statistic, df, p_value


# 3. 计算KMO
kmo_p, msa_p = calculate_kmo(pearson)
kmo_q, msa_q = calculate_kmo(polychoric)

msa_result = pd.DataFrame({
    "item": pearson.columns,
    "MSA_pearson": msa_p,
    "MSA_polychoric": msa_q
})

# 4. Bartlett球形检验
stat, dof, p_value = bartlett_test(pearson, n)

summary = pd.DataFrame({
    "matrix": ["Pearson", "Polychoric"],
    "KMO": [kmo_p, kmo_q],
    "MSA_min": [msa_p.min(), msa_q.min()],
    "MSA_max": [msa_p.max(), msa_q.max()],
    "Bartlett_chi2": [stat, np.nan],
    "Bartlett_df": [dof, np.nan],
    "Bartlett_p": [p_value, np.nan]
})

# 5. 输出结果
print("各题MSA：")
print(msa_result.round(3).to_string(index=False))

print("\n因子分析适用性检验：")
print(summary.round(3).to_string(index=False))

print(f"\nBartlett p值：{p_value:.3e}")

# 6. 保存结果
msa_result.to_csv(
    OUTPUT / "02_item_msa.csv",
    index=False,
    encoding="utf-8-sig"
)

summary.to_csv(
    OUTPUT / "02_factorability.csv",
    index=False,
    encoding="utf-8-sig"
)