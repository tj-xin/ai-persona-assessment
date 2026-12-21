
from pathlib import Path
import runpy

import numpy as np
import pandas as pd
from scipy.optimize import minimize
from joblib import Parallel, delayed

ROOT = Path(__file__).resolve().parents[2]
BASE = Path(__file__).resolve().parent
OUTPUT = BASE / "output"


# 1. 共同因子特征值
def common_factor_eigenvalues(R):
    R = np.asarray(R, dtype=float)
    k = len(R)

    # 如果重抽样相关矩阵不是正定矩阵，进行修正
    eig, vec = np.linalg.eigh(R)

    if eig.min() <= 1e-8:
        R = (vec * np.maximum(eig, 1e-8)) @ vec.T
        d = np.sqrt(np.diag(R))
        R = R / np.outer(d, d)

    # 初始独特方差
    u0 = 1 / np.diag(np.linalg.inv(R))
    u0 = np.clip(u0, 0.005, 1)

    # 单因子MINRES估计
    def objective(u):
        reduced = R.copy()
        np.fill_diagonal(reduced, 1 - u)

        eig, vec = np.linalg.eigh(reduced)

        lam = max(eig[-1], 0)
        v = vec[:, -1]

        loss = np.sum(reduced ** 2) - lam ** 2

        grad = -2 * (1 - u) + 2 * lam * v ** 2

        return loss, grad

    fit = minimize(
        objective,
        u0,
        jac=True,
        method="L-BFGS-B",
        bounds=[(0.005, 1)] * k
    )

    if not fit.success:
        fit = minimize(
            objective,
            fit.x,
            jac=True,
            method="SLSQP",
            bounds=[(0.005, 1)] * k
        )

    if not fit.success:
        raise RuntimeError("MINRES estimation failed")

    reduced = R.copy()
    np.fill_diagonal(reduced, 1 - fit.x)

    return np.linalg.eigvalsh(reduced)[::-1]


# 2. 计算两类特征值
def get_eigenvalues(R):
    initial = np.linalg.eigvalsh(R)[::-1]
    common = common_factor_eigenvalues(R)

    return np.stack([initial, common])


# 3. 单次随机重抽样分析
def one_resample(sample, method, poly_func):

    if method == "pearson":
        R = np.corrcoef(sample, rowvar=False)
    else:
        R = poly_func(
            pd.DataFrame(sample)
        ).to_numpy()

    return get_eigenvalues(R)


# 4. 平行分析
def parallel_analysis(X, B, method, rng, poly_func):

    n, k = X.shape

    # 每道题分别进行有放回重抽样
    samples = [
        X[
            rng.integers(0, n, size=(n, k)),
            np.arange(k)
        ]
        for _ in range(B)
    ]

    results = Parallel(
        n_jobs=4,
        verbose=10
    )(
        delayed(one_resample)(
            sample, method, poly_func
        )
        for sample in samples
    )

    return np.percentile(
        np.asarray(results),
        95,
        axis=0
    )


# 5. 判断连续保留的因子数量
def retained_count(observed, threshold):
    failed = np.flatnonzero(observed <= threshold)

    if len(failed):
        return int(failed[0])

    return len(observed)


if __name__ == "__main__":

    # 6. 复用之前的多分相关函数
    poly_func = runpy.run_path(
        str(BASE / "01_correlation.py")
    )["polychoric_matrix"]

    # 7. 读取数据及相关矩阵
    items = [f"Q{i:02d}" for i in range(1, 25)]

    X = pd.read_csv(
        ROOT / "data/processed/cleaned_responses.csv"
    )[items].to_numpy()

    Rp = pd.read_csv(
        OUTPUT / "01_pearson_matrix.csv",
        index_col=0
    ).to_numpy()

    Rq = pd.read_csv(
        OUTPUT / "01_polychoric_matrix.csv",
        index_col=0
    ).to_numpy()

    # 8. 观测特征值
    obs_p = get_eigenvalues(Rp)
    obs_q = get_eigenvalues(Rq)

    print("Pearson初始特征值：",
          obs_p[0, :6].round(3))

    print("多分相关初始特征值：",
          obs_q[0, :6].round(3))

    print("Pearson Kaiser保留数：",
          (obs_p[0] > 1).sum())

    print("多分相关 Kaiser保留数：",
          (obs_q[0] > 1).sum())

    # 9. 平行分析
    rng = np.random.default_rng(20261221)

    print("\n开始Pearson平行分析...")
    threshold_p = parallel_analysis(
        X, 1000, "pearson", rng, poly_func
    )

    print("\n开始多分相关平行分析...")
    threshold_q = parallel_analysis(
        X, 200, "polychoric", rng, poly_func
    )

    # 10. 汇总结果
    result = pd.DataFrame({
        "factor": np.arange(1, 25),

        "pearson_initial": obs_p[0],
        "pearson_initial_95": threshold_p[0],

        "pearson_common": obs_p[1],
        "pearson_common_95": threshold_p[1],

        "polychoric_initial": obs_q[0],
        "polychoric_initial_95": threshold_q[0],

        "polychoric_common": obs_q[1],
        "polychoric_common_95": threshold_q[1]
    })

    print("\n平行分析结果（前8个因子）：")
    print(result.head(8).round(3).to_string(index=False))

    print("\nPearson初始特征值保留数：",
          retained_count(obs_p[0], threshold_p[0]))

    print("Pearson共同因子保留数：",
          retained_count(obs_p[1], threshold_p[1]))

    print("多分相关初始特征值保留数：",
          retained_count(obs_q[0], threshold_q[0]))

    print("多分相关共同因子保留数：",
          retained_count(obs_q[1], threshold_q[1]))

    result.to_csv(
        OUTPUT / "03_parallel_analysis.csv",
        index=False,
        encoding="utf-8-sig"
    )