
from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib import font_manager

BASE = Path(__file__).resolve().parent
OUTPUT = BASE / "output"
FIGURES = BASE / "figures"

result = pd.read_csv(OUTPUT / "03_parallel_analysis.csv")

# 1. 统一图形样式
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
    "font.size": 11,
    "axes.unicode_minus": False,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "pdf.fonttype": 42,
    "savefig.facecolor": "white"
})

blue = "#376FA8"
orange = "#D1872C"

fig, axes = plt.subplots(1, 2, figsize=(12, 5.4))

# 2. 左图：碎石图
ax = axes[0]
scree = result.head(10)

ax.plot(
    scree["factor"], scree["pearson_initial"],
    color=blue, marker="o",
    linewidth=1.8, markersize=5.5
)

ax.plot(
    scree["factor"], scree["polychoric_initial"],
    color=orange, marker="^",
    linewidth=1.8, markersize=6
)

ax.axhline(
    1, color="#888888",
    linestyle="--", linewidth=1
)

ax.text(10, 1.12, "λ = 1",
        ha="right", color="#666666", fontsize=10)

ax.set_title("A. 碎石图", loc="left",
             fontsize=14, fontweight="bold")
ax.set_xlabel("因子／成分序号")
ax.set_ylabel("初始特征值")
ax.set_xticks(range(1, 11))

# 3. 右图：共同因子平行分析
ax = axes[1]
pa = result.head(8)

ax.plot(
    pa["factor"], pa["pearson_common"],
    color=blue, marker="o",
    linewidth=1.8, markersize=5.5,
    label="Pearson观测值"
)

ax.plot(
    pa["factor"], pa["polychoric_common"],
    color=orange, marker="^",
    linewidth=1.8, markersize=6,
    label="多分相关观测值"
)

ax.plot(
    pa["factor"], pa["pearson_common_95"],
    color=blue, marker="o",
    markerfacecolor="white",
    linestyle="--", linewidth=1.4,
    label="Pearson随机95%分位数"
)

ax.plot(
    pa["factor"], pa["polychoric_common_95"],
    color=orange, marker="^",
    markerfacecolor="white",
    linestyle="--", linewidth=1.4,
    label="多分相关随机95%分位数"
)

ax.axvline(
    3.5, color="#888888",
    linestyle=":", linewidth=1
)

ax.set_title("B. 平行分析（共同因子特征值）",
             loc="left", fontsize=14, fontweight="bold")
ax.set_xlabel("因子序号")
ax.set_ylabel("共同因子特征值")
ax.set_xticks(range(1, 9))

# 4. 图形细节与共享图例
for ax in axes:
    ax.grid(
        axis="y", color="#E5E5E5",
        linewidth=0.7
    )
    ax.set_axisbelow(True)

handles, labels = axes[1].get_legend_handles_labels()

fig.legend(
    handles, labels,
    loc="lower center",
    bbox_to_anchor=(0.5, 0.01),
    ncol=2,
    frameon=False,
    fontsize=10
)

fig.subplots_adjust(
    left=0.08, right=0.98,
    top=0.88, bottom=0.23,
    wspace=0.30
)

# 5. 保存图片
for ext in ["png", "pdf"]:
    fig.savefig(
        FIGURES / f"03_factor_retention.{ext}",
        dpi=300,
        bbox_inches="tight"
    )

plt.show()