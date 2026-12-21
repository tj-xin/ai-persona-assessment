
from pathlib import Path
from itertools import permutations

import numpy as np
import pandas as pd
from factor_analyzer import FactorAnalyzer, Rotator

BASE = Path(__file__).resolve().parent
OUTPUT = BASE / "output"

R = pd.read_csv(
    OUTPUT / "01_polychoric_matrix.csv",
    index_col=0
)

items = R.columns.tolist()


# 1. 提取三个公共因子
fa = FactorAnalyzer(
    n_factors=3,
    method="minres",
    rotation=None,
    is_corr_matrix=True
)

fa.fit(R.to_numpy())


# 2. Promax斜交旋转
rotator = Rotator(
    method="promax",
    power=4
)

L = rotator.fit_transform(fa.loadings_)
Phi = rotator.phi_


# 3. 对齐因子排列顺序
# 因子排列与正负方向本身具有不确定性
groups = [
    np.arange(0, 8),
    np.arange(8, 16),
    np.arange(16, 24)
]

best_order = max(
    permutations(range(3)),
    key=lambda order: sum(
        np.abs(L[groups[i], order[i]]).sum()
        for i in range(3)
    )
)

L = L[:, list(best_order)]
Phi = Phi[np.ix_(best_order, best_order)]


# 统一因子载荷方向
signs = np.array([
    1 if L[groups[i], i].mean() >= 0 else -1
    for i in range(3)
])

L = L * signs
Phi = Phi * np.outer(signs, signs)


# 4. 计算公因子方差
# 斜交旋转下，共同部分协方差为 L Phi L'
common_cov = L @ Phi @ L.T

communalities = np.diag(common_cov)
uniquenesses = 1 - communalities

variance_explained = communalities.sum() / len(items)


# 5. 计算主载荷与最大交叉载荷
abs_L = np.abs(L)

main_factor = np.argmax(abs_L, axis=1)
sorted_loadings = np.sort(abs_L, axis=1)

main_loading = sorted_loadings[:, -1]
cross_loading = sorted_loadings[:, -2]

expected_factor = np.repeat(np.arange(3), 8)

loading_result = pd.DataFrame({
    "item": items,
    "expected": [f"D{i+1}" for i in expected_factor],
    "F1": L[:, 0],
    "F2": L[:, 1],
    "F3": L[:, 2],
    "communality": communalities,
    "uniqueness": uniquenesses,
    "main_loading": main_loading,
    "cross_loading": cross_loading,
    "assigned": [f"D{i+1}" for i in main_factor]
})


# 6. 因子间相关矩阵
phi_result = pd.DataFrame(
    Phi,
    index=["F1", "F2", "F3"],
    columns=["F1", "F2", "F3"]
)


# 7. 计算残差相关RMSR
residual = R.to_numpy() - common_cov
idx = np.triu_indices(len(items), k=1)

rmsr = np.sqrt(
    np.mean(residual[idx] ** 2)
)


# 8. 输出结果
print("\nPromax旋转后的模式矩阵：")

print(loading_result.round(3)
      .to_string(index=False))

print("\n因子间相关矩阵：")
print(phi_result.round(3))

print("\nEFA结果汇总：")
print("共同方差解释比例：",
      f"{variance_explained:.2%}")

print("最小主载荷：",
      round(main_loading.min(), 3))

print("最大交叉载荷：",
      round(cross_loading.max(), 3))

print("公因子方差范围：",
      round(communalities.min(), 3),
      round(communalities.max(), 3))

print("与预设维度归属一致的题目数：",
      (main_factor == expected_factor).sum())

print("交叉载荷达到0.30的题目数：",
      (cross_loading >= 0.30).sum())

print("Heywood案例数：",
      (uniquenesses <= 0).sum())

print("RMSR：", round(rmsr, 3))


# 9. 保存结果
loading_result.to_csv(
    OUTPUT / "04_factor_loadings.csv",
    index=False,
    encoding="utf-8-sig"
)

phi_result.to_csv(
    OUTPUT / "04_factor_correlations.csv"
)

pd.DataFrame(
    residual, index=items, columns=items
).to_csv(OUTPUT / "04_residual_matrix.csv")

pd.DataFrame([{
    "n_factors": 3,
    "variance_explained": variance_explained,
    "min_main_loading": main_loading.min(),
    "max_cross_loading": cross_loading.max(),
    "min_communality": communalities.min(),
    "max_communality": communalities.max(),
    "rmsr": rmsr,
    "matched_items": (main_factor == expected_factor).sum()
}]).to_csv(
    OUTPUT / "04_efa_summary.csv",
    index=False
)


# 10. 因子载荷热图
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib import font_manager

FIGURES = BASE / "figures"

available_fonts = {
    f.name for f in font_manager.fontManager.ttflist
}

font = next(
    (f for f in ["Microsoft YaHei", "SimHei",
                 "Noto Sans CJK SC"] if f in available_fonts),
    None
)

plt.rcParams.update({
    "font.family": font or "DejaVu Sans",
    "axes.unicode_minus": False,
    "font.size": 10,
    "pdf.fonttype": 42,
    "savefig.facecolor": "white"
})

cmap = LinearSegmentedColormap.from_list(
    "loading_blue",
    ["#F0F4F8", "#9DBCD1", "#24688E"]
)

fig, ax = plt.subplots(figsize=(7.4, 9.6))

im = ax.imshow(
    abs_L,
    cmap=cmap,
    vmin=0,
    vmax=0.85,
    aspect="auto"
)

# 单元格数值
for i in range(L.shape[0]):
    for j in range(L.shape[1]):

        is_main = j == main_factor[i]

        ax.text(
            j, i,
            f"{L[i, j]:.2f}",
            ha="center",
            va="center",
            fontsize=10,
            fontweight="bold" if is_main else "normal",
            color="white" if abs_L[i, j] >= 0.48
            else "#263746"
        )

# 坐标轴标签
ax.set_xticks(range(3))
ax.set_xticklabels([
    "F1\nAI协作主动性",
    "F2\nAI信息核验倾向",
    "F3\nAI伦理风险审慎倾向"
])

ax.set_yticks(range(24))
ax.set_yticklabels(items)

# 单元格分隔线
ax.set_xticks(np.arange(-0.5, 3, 1), minor=True)
ax.set_yticks(np.arange(-0.5, 24, 1), minor=True)

ax.grid(
    which="minor", color="white",
    linewidth=1.0
)

ax.axhline(7.5, color="#6D8799", linewidth=1.4)
ax.axhline(15.5, color="#6D8799", linewidth=1.4)

ax.tick_params(which="both", length=0)

for spine in ax.spines.values():
    spine.set_visible(False)

ax.set_title(
    "三因子Promax模式矩阵",
    fontsize=16,
    fontweight="bold",
    pad=15
)

cbar = fig.colorbar(
    im, ax=ax,
    shrink=0.45,
    pad=0.045,
    ticks=[0, 0.2, 0.4, 0.6, 0.8]
)

cbar.ax.set_title("|载荷|", fontsize=10, pad=8)
cbar.outline.set_visible(False)

plt.tight_layout()

for ext in ["png", "pdf"]:
    fig.savefig(
        FIGURES / f"04_factor_loadings_heatmap.{ext}",
        dpi=300,
        bbox_inches="tight"
    )

plt.show()