
from pathlib import Path
from itertools import permutations

import numpy as np
import pandas as pd
from factor_analyzer import FactorAnalyzer, Rotator

BASE = Path(__file__).resolve().parent
ROOT = BASE.parents[1]
OUTPUT = BASE / "output"

n = len(pd.read_csv(
    ROOT / "data/processed/cleaned_responses.csv"
))

Rp = pd.read_csv(
    OUTPUT / "01_pearson_matrix.csv",
    index_col=0
).to_numpy()

Rq = pd.read_csv(
    OUTPUT / "01_polychoric_matrix.csv",
    index_col=0
).to_numpy()

reference = pd.read_csv(
    OUTPUT / "04_factor_loadings.csv"
)[["F1", "F2", "F3"]].to_numpy()


# 1. 主轴因子法 PAF
def paf(R, k, tol=1e-8, max_iter=1000):

    h2 = 1 - 1 / np.diag(np.linalg.inv(R))

    for _ in range(max_iter):

        reduced = R.copy()
        np.fill_diagonal(reduced, h2)

        eig, vec = np.linalg.eigh(reduced)

        L = vec[:, -k:] * np.sqrt(
            np.maximum(eig[-k:], 0)
        )

        L = L[:, ::-1]

        new_h2 = np.sum(L ** 2, axis=1)

        if np.max(np.abs(new_h2 - h2)) < tol:
            return L

        h2 = new_h2

    raise RuntimeError("PAF did not converge")


# 2. 统一因子分析函数
def fit_efa(R, k, method, rotation):

    if method == "minres":

        fa = FactorAnalyzer(
            n_factors=k,
            method="minres",
            rotation=None,
            is_corr_matrix=True
        )

        fa.fit(R)
        L = fa.loadings_

    elif method == "paf":
        L = paf(R, k)

    if k == 1:
        return L, np.eye(k)

    rotator = Rotator(method=rotation)
    L = rotator.fit_transform(L)

    Phi = rotator.phi_

    if Phi is None:
        Phi = np.eye(k)

    return L, Phi


# 3. 计算模型评价指标
def fit_metrics(R, L, Phi):

    p, k = L.shape

    common = L @ Phi @ L.T
    h2 = np.diag(common)

    residual = R - common

    idx = np.triu_indices(p, k=1)

    rmsr = np.sqrt(
        np.mean(residual[idx] ** 2)
    )

    # 复现psych::fa的信息准则计算口径
    Sigma = common + np.diag(1 - h2)

    sign_s, logdet_s = np.linalg.slogdet(Sigma)
    sign_r, logdet_r = np.linalg.slogdet(R)

    if sign_s <= 0 or sign_r <= 0:
        bic = np.nan
    else:
        F = (
            logdet_s - logdet_r
            + np.trace(np.linalg.solve(Sigma, R))
            - p
        )

        df = ((p - k) ** 2 - p - k) / 2

        statistic = (
            n - 1 - (2 * p + 5) / 6 - 2 * k / 3
        ) * F

        bic = statistic - df * np.log(n)

    sorted_L = np.sort(np.abs(L), axis=1)

    main = sorted_L[:, -1]

    if k > 1:
        cross = sorted_L[:, -2]
    else:
        cross = np.zeros(p)

    return {
        "common_variance_pct": h2.mean() * 100,
        "RMSR": rmsr,
        "BIC": bic,
        "min_main": main.min(),
        "max_cross": cross.max(),
        "cross_ge_030": (cross >= 0.30).sum()
    }


# 4. 比较1至5个因子模型
number_results = []

for k in range(1, 6):

    L, Phi = fit_efa(
        Rq, k, "minres", "promax"
    )

    number_results.append({
        "n_factors": k,
        **fit_metrics(Rq, L, Phi)
    })

    if k == 4:
        print("4因子解中Q04的绝对载荷：",
              np.sort(np.abs(L[3]))[::-1].round(3))

number_result = pd.DataFrame(number_results)

print("\n不同因子数量比较：")
print(number_result.round(3).to_string(index=False))

number_result.to_csv(
    OUTPUT / "05_factor_number_comparison.csv",
    index=False
)


# 5. Tucker同余系数
def congruence(a, b):
    return np.dot(a, b) / (
        np.linalg.norm(a) * np.linalg.norm(b)
    )


def align_factors(L, Phi, reference):

    best_order = max(
        permutations(range(3)),
        key=lambda order: sum(
            abs(congruence(
                reference[:, i],
                L[:, order[i]]
            ))
            for i in range(3)
        )
    )

    L = L[:, list(best_order)]
    Phi = Phi[np.ix_(best_order, best_order)]

    signs = np.array([
        1 if congruence(reference[:, i], L[:, i]) >= 0
        else -1
        for i in range(3)
    ])

    L = L * signs
    Phi = Phi * np.outer(signs, signs)

    return L, Phi


# 6. 比较五种分析方案
schemes = [
    ("Main", Rq, "minres", "promax"),
    ("A", Rq, "minres", "oblimin"),
    ("B", Rq, "minres", "varimax"),
    ("C", Rp, "paf", "promax"),
    ("D", Rp, "paf", "varimax")
]

sensitivity_results = []

for name, R, method, rotation in schemes:

    L, Phi = fit_efa(
        R, 3, method, rotation
    )

    L, Phi = align_factors(
        L, Phi, reference
    )

    tcc = [
        congruence(reference[:, i], L[:, i])
        for i in range(3)
    ]

    matched = (
        np.argmax(np.abs(L), axis=1)
        == np.repeat(np.arange(3), 8)
    ).sum()

    metrics = fit_metrics(R, L, Phi)

    sensitivity_results.append({
        "scheme": name,
        "common_variance_pct":
            metrics["common_variance_pct"],
        "min_main": metrics["min_main"],
        "max_cross": metrics["max_cross"],
        "matched_items": matched,
        "min_TCC": min(tcc),
        "RMSR": metrics["RMSR"]
    })

sensitivity_result = pd.DataFrame(
    sensitivity_results
)

print("\n不同因子分析方案的敏感性比较：")
print(sensitivity_result.round(3).to_string(index=False))

sensitivity_result.to_csv(
    OUTPUT / "05_efa_sensitivity.csv",
    index=False
)