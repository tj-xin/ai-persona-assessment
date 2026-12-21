
from pathlib import Path
from itertools import combinations

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.colors import TwoSlopeNorm, LinearSegmentedColormap
from matplotlib import font_manager
from scipy.stats import norm, multivariate_normal
from scipy.optimize import minimize_scalar


ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data/processed/cleaned_responses.csv"
OUTPUT = Path(__file__).resolve().parent / "output"
FIGURES = Path(__file__).resolve().parent / "figures"

OUTPUT.mkdir(exist_ok=True)
FIGURES.mkdir(exist_ok=True)


# 1. 多分相关系数
def polychoric_corr(x, y):
    table = pd.crosstab(x, y).to_numpy()

    def thresholds(counts):
        probs = np.cumsum(counts)[:-1] / counts.sum()
        return np.r_[-np.inf, norm.ppf(probs), np.inf]

    a = thresholds(table.sum(axis=1))
    b = thresholds(table.sum(axis=0))

    def neg_loglik(rho):
        cdf = np.zeros((len(a), len(b)))

        cdf[-1, :] = norm.cdf(b)
        cdf[:, -1] = norm.cdf(a)

        for i in range(1, len(a) - 1):
            for j in range(1, len(b) - 1):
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

    if not fit.success:
        raise RuntimeError("Polychoric estimation failed")

    return fit.x


# 2. 多分相关矩阵
def polychoric_matrix(X):
    k = X.shape[1]
    R = np.eye(k)

    for i, j in combinations(range(k), 2):
        R[i, j] = R[j, i] = polychoric_corr(
            X.iloc[:, i], X.iloc[:, j]
        )

    return pd.DataFrame(
        R, index=X.columns, columns=X.columns
    )


if __name__ == "__main__":

    # 3. 读取数据
    df = pd.read_csv(DATA)

    items = [f"Q{i:02d}" for i in range(1, 25)]
    X = df[items]

    assert X.notna().all().all()
    assert X.isin(range(1, 6)).all().all()

    # 4. 计算相关矩阵
    pearson = X.corr()
    polychoric = polychoric_matrix(X)

    pearson.to_csv(OUTPUT / "01_pearson_matrix.csv")
    polychoric.to_csv(OUTPUT / "01_polychoric_matrix.csv")

    # 5. 两种相关矩阵总体比较
    idx = np.triu_indices(24, k=1)

    p = pearson.to_numpy()[idx]
    q = polychoric.to_numpy()[idx]

    print("样本量：", len(X))
    print("题目数：", X.shape[1])
    print("题对数量：", len(p))

    print("\nPearson相关范围：",
          round(p.min(), 3), round(p.max(), 3))

    print("多分相关范围：",
          round(q.min(), 3), round(q.max(), 3))

    print("Pearson平均绝对相关：", round(abs(p).mean(), 3))
    print("多分平均绝对相关：", round(abs(q).mean(), 3))

    print("两矩阵对应相关系数的相关：",
          round(np.corrcoef(p, q)[0, 1], 3))

    print("平均差：", round((q - p).mean(), 3))
    print("最大绝对差：", round(abs(q - p).max(), 3))

    print("多分相关矩阵最小特征值：",
          np.linalg.eigvalsh(polychoric).min())

    # 6. 分块相关统计
    blocks = {
        "D1": list(range(0, 8)),
        "D2": list(range(8, 16)),
        "D3": list(range(16, 24))
    }

    results = []

    for i, (name1, rows) in enumerate(blocks.items()):
        for j, (name2, cols) in enumerate(blocks.items()):

            if j < i:
                continue

            record = {"block": f"{name1}-{name2}"}

            for label, R in [
                ("pearson", pearson),
                ("polychoric", polychoric)
            ]:
                sub = R.to_numpy()[np.ix_(rows, cols)]

                if i == j:
                    values = sub[np.triu_indices(8, k=1)]
                else:
                    values = sub.flatten()

                record[f"{label}_mean"] = values.mean()
                record[f"{label}_min"] = values.min()
                record[f"{label}_max"] = values.max()

            results.append(record)

    result = pd.DataFrame(results)

    print("\n分块相关统计：")
    print(result.round(3).to_string(index=False))

    result.to_csv(
        OUTPUT / "01_correlation_summary.csv",
        index=False,
        encoding="utf-8-sig"
    )

    # 7. 绘制双相关矩阵热图
    available_fonts = {
        f.name for f in font_manager.fontManager.ttflist
    }

    chinese_font = next(
        (f for f in ["Microsoft YaHei", "SimHei",
                     "Noto Sans CJK SC"] if f in available_fonts),
        None
    )

    plt.rcParams.update({
        "font.family": chinese_font or "DejaVu Sans",
        "axes.unicode_minus": False,
        "font.size": 10,
        "pdf.fonttype": 42,
        "savefig.facecolor": "white"
    })

    cmap = LinearSegmentedColormap.from_list(
        "academic_diverging",
        ["#496A9F", "#F7F7F7", "#AE2638"]
    )
    cmap.set_bad("#A0A0A0")

    color_norm = TwoSlopeNorm(
        vmin=-0.3,
        vcenter=0,
        vmax=0.7
    )

    fig, axes = plt.subplots(
        1, 2, figsize=(12.8, 7.1)
    )

    titles = (
        ["A. Pearson相关矩阵", "B. 多分相关矩阵"]
        if chinese_font else
        ["A. Pearson Correlation", "B. Polychoric Correlation"]
    )

    for i, (ax, R, title) in enumerate(zip(
        axes, [pearson, polychoric], titles
    )):
        display = R.to_numpy().copy()
        np.fill_diagonal(display, np.nan)

        mesh = ax.pcolormesh(
            display,
            cmap=cmap,
            norm=color_norm,
            edgecolors="white",
            linewidth=0.25
        )

        ax.set_aspect("equal")
        ax.invert_yaxis()

        ax.set_xticks(np.arange(24) + 0.5)
        ax.set_xticklabels(items, rotation=90, fontsize=8)

        ax.set_yticks(np.arange(24) + 0.5)
        ax.set_yticklabels(
            items if i == 0 else [],
            fontsize=8
        )

        ax.tick_params(length=0)

        for boundary in [8, 16]:
            ax.axvline(boundary, color="#333333", linewidth=1.1)
            ax.axhline(boundary, color="#333333", linewidth=1.1)

        ax.set_title(title, fontsize=14,
                     fontweight="bold", pad=14)

    fig.subplots_adjust(
        left=0.07, right=0.97,
        top=0.94, bottom=0.19,
        wspace=0.08
    )

    # 两张热图共享色标
    cax = fig.add_axes([0.32, 0.09, 0.36, 0.024])

    cbar = fig.colorbar(
        mesh,
        cax=cax,
        orientation="horizontal",
        ticks=[-0.2, 0, 0.2, 0.4, 0.6]
    )

    cbar.set_label(
        "相关系数 r" if chinese_font else "Correlation coefficient r"
    )
    cbar.outline.set_visible(False)

    for ext in ["png", "pdf"]:
        fig.savefig(
            FIGURES / f"01_correlation_heatmaps.{ext}",
            dpi=300,
            bbox_inches="tight"
        )

    plt.show()