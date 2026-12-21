
from pathlib import Path
import warnings
import pandas as pd
import numpy as np
from factor_analyzer import FactorAnalyzer

warnings.filterwarnings(
    "ignore",
    message=".*force_all_finite.*",
    category=FutureWarning
)

# 1. 路径与数据
ROOT = Path(__file__).resolve().parents[2]
OUTPUT = Path(__file__).resolve().parent / "output"

raw = pd.read_csv(ROOT / "data/raw/raw_responses.csv")
clean = pd.read_csv(ROOT / "data/processed/cleaned_responses.csv")

dimensions = {
    "D1": [f"Q{i:02d}" for i in range(1, 9)],
    "D2": [f"Q{i:02d}" for i in range(9, 17)],
    "D3": [f"Q{i:02d}" for i in range(17, 25)]
}

# 2. 信度计算函数
def cronbach_alpha(X):
    k = X.shape[1]
    return k / (k - 1) * (
        1 - X.var(axis=0, ddof=1).sum()
        / X.sum(axis=1).var(ddof=1)
    )


def mcdonald_omega(X):
    fa = FactorAnalyzer(
        n_factors=1,
        method="ml",
        rotation=None
    )
    fa.fit(X)

    loadings = fa.loadings_.flatten()
    uniqueness = fa.get_uniquenesses()

    common_var = np.sum(loadings) ** 2

    return common_var / (common_var + uniqueness.sum())


# 3. Bootstrap 置信区间
B = 1000
rng = np.random.default_rng(20261221)

bootstrap_results = []

for dim, questions in dimensions.items():
    X = clean[questions]
    n = len(X)

    alpha_boot = []
    omega_boot = []

    for b in range(B):
        indices = rng.choice(n, size=n, replace=True)
        sample = X.iloc[indices]

        alpha_boot.append(cronbach_alpha(sample))
        omega_boot.append(mcdonald_omega(sample))

    alpha_ci = np.percentile(alpha_boot, [2.5, 97.5])
    omega_ci = np.percentile(omega_boot, [2.5, 97.5])

    bootstrap_results.append({
        "dimension": dim,
        "alpha": cronbach_alpha(X),
        "alpha_lower": alpha_ci[0],
        "alpha_upper": alpha_ci[1],
        "omega": mcdonald_omega(X),
        "omega_lower": omega_ci[0],
        "omega_upper": omega_ci[1]
    })

    print(f"{dim} Bootstrap completed")

bootstrap_result = pd.DataFrame(bootstrap_results)

print("\nBootstrap 95%置信区间：")
print(bootstrap_result.round(3).to_string(index=False))

bootstrap_result.to_csv(
    OUTPUT / "04_bootstrap_ci.csv",
    index=False,
    encoding="utf-8-sig"
)

# 4. 清洗前后信度比较
sensitivity_results = []

for dim, questions in dimensions.items():
    X_raw = raw[questions]
    X_clean = clean[questions]

    alpha_raw = cronbach_alpha(X_raw)
    alpha_clean = cronbach_alpha(X_clean)
    omega_raw = mcdonald_omega(X_raw)
    omega_clean = mcdonald_omega(X_clean)

    sensitivity_results.append({
        "dimension": dim,
        "alpha_raw": alpha_raw,
        "alpha_clean": alpha_clean,
        "delta_alpha": alpha_raw - alpha_clean,
        "omega_raw": omega_raw,
        "omega_clean": omega_clean,
        "delta_omega": omega_raw - omega_clean
    })

sensitivity_result = pd.DataFrame(sensitivity_results)

print("\n清洗前后信度比较：")
print(sensitivity_result.round(3).to_string(index=False))

sensitivity_result.to_csv(
    OUTPUT / "04_cleaning_sensitivity.csv",
    index=False,
    encoding="utf-8-sig"
)


# 5. 序数 alpha 与分半信度
from itertools import combinations
from scipy.stats import norm, multivariate_normal
from scipy.optimize import minimize_scalar


def polychoric_corr(x, y):
    # 建立两个题目的列联表
    table = pd.crosstab(x, y).reindex(
        index=range(1, 6),
        columns=range(1, 6),
        fill_value=0
    ).to_numpy()

    # 根据边际作答比例估计分类阈值
    def thresholds(counts):
        probs = np.cumsum(counts)[:-1] / counts.sum()
        return np.r_[-np.inf, norm.ppf(probs), np.inf]

    a = thresholds(table.sum(axis=1))
    b = thresholds(table.sum(axis=0))

    # 多分相关系数的负对数似然
    def neg_loglik(rho):
        cdf = np.zeros((6, 6))

        for i in range(1, 6):
            for j in range(1, 6):
                if np.isneginf(a[i]) or np.isneginf(b[j]):
                    continue
                elif np.isposinf(a[i]):
                    cdf[i, j] = norm.cdf(b[j])
                elif np.isposinf(b[j]):
                    cdf[i, j] = norm.cdf(a[i])
                else:
                    cdf[i, j] = multivariate_normal.cdf(
                        [a[i], b[j]],
                        mean=[0, 0],
                        cov=[[1, rho], [rho, 1]]
                    )

        probs = np.diff(np.diff(cdf, axis=0), axis=1)
        probs = np.clip(probs, 1e-15, 1)

        return -np.sum(table * np.log(probs))

    fit = minimize_scalar(
        neg_loglik,
        bounds=(-0.995, 0.995),
        method="bounded"
    )

    return fit.x


def ordinal_alpha(X):
    k = X.shape[1]
    R = np.eye(k)

    for i, j in combinations(range(k), 2):
        R[i, j] = R[j, i] = polychoric_corr(
            X.iloc[:, i], X.iloc[:, j]
        )

    return k / (k - 1) * (1 - k / R.sum())


def guttman_lambda4(X):
    k = X.shape[1]
    X = X.to_numpy()
    total_var = X.sum(axis=1).var(ddof=1)

    values = []

    # 固定第一道题属于A组，避免重复拆分
    for size in range(1, k):
        for subset in combinations(range(1, k), size - 1):
            group_a = (0,) + subset
            group_b = [
                i for i in range(k) if i not in group_a
            ]

            var_a = X[:, group_a].sum(axis=1).var(ddof=1)
            var_b = X[:, group_b].sum(axis=1).var(ddof=1)

            lambda4 = 2 * (1 - (var_a + var_b) / total_var)
            values.append(lambda4)

    return max(values)


# 6. 分维度计算
alternative_results = []

for dim, questions in dimensions.items():
    X = clean[questions]
    X_std = (X - X.mean()) / X.std(ddof=1)

    alternative_results.append({
        "dimension": dim,
        "alpha": cronbach_alpha(X),
        "ordinal_alpha": ordinal_alpha(X),
        "lambda4_raw": guttman_lambda4(X),
        "lambda4_standardized": guttman_lambda4(X_std)
    })

alternative_result = pd.DataFrame(alternative_results)

print("\n替代信度估计结果：")
print(alternative_result.round(3).to_string(index=False))

alternative_result.to_csv(
    OUTPUT / "04_alternative_reliability.csv",
    index=False,
    encoding="utf-8-sig"
)