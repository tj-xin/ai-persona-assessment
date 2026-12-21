from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm

BASE = Path(__file__).resolve().parent
ROOT = BASE.parents[1]
OUTPUT = BASE / "output"
FIGURES = BASE / "figures"

df = pd.read_csv(
    ROOT / "data/processed/cleaned_responses.csv"
)

dims = ["D1", "D2", "D3"]
names = [
    "AI协作主动性",
    "AI信息核验倾向",
    "AI伦理风险审慎倾向"
]

colors = ["#376FA8", "#C57F25", "#438D75"]

# 1. 三个连续维度描述性统计
summary = df[dims].describe().T

summary["above_threshold"] = (
    df[dims] > 3
).sum()

summary["above_proportion"] = (
    df[dims] > 3
).mean()

print("三维得分描述性统计：")
print(summary.round(3).to_string())

summary.to_csv(
    OUTPUT / "02_dimension_summary.csv",
    encoding="utf-8-sig"
)

# 2. 不同Persona的平均画像
order = [
    "HHH", "HHL", "HLH", "HLL",
    "LHH", "LHL", "LLH", "LLL"
]

profile = df.groupby(
    "persona_code"
)[dims].mean().reindex(order)

counts = df["persona_code"].value_counts().reindex(
    order, fill_value=0
)

profile.insert(0, "n", counts)

print("\nPersona三维平均画像：")
print(profile.round(3).to_string())

profile.to_csv(
    OUTPUT / "02_persona_profiles.csv",
    encoding="utf-8-sig"
)

# 3. 图形设置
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

def save_figure(fig, filename):
    for ext in ["png", "pdf"]:
        fig.savefig(
            FIGURES / f"{filename}.{ext}",
            dpi=300,
            bbox_inches="tight"
        )


# 4. 三维分布图：小提琴图 + 箱线图 + 个体散点
fig, ax = plt.subplots(figsize=(9, 6.5))

positions = np.arange(1, 4)
values = [df[d].to_numpy() for d in dims]

violin = ax.violinplot(
    values,
    positions=positions,
    widths=0.72,
    showextrema=False
)

for body, color in zip(violin["bodies"], colors):
    body.set_facecolor(color)
    body.set_edgecolor(color)
    body.set_alpha(0.20)

rng = np.random.default_rng(20261221)

for pos, value, color in zip(
    positions, values, colors
):
    jitter = rng.uniform(-0.13, 0.13, len(value))

    ax.scatter(
        pos + jitter, value,
        s=10, alpha=0.24,
        color=color, edgecolors="none"
    )

ax.boxplot(
    values,
    positions=positions,
    widths=0.16,
    showfliers=False,
    patch_artist=True,
    boxprops={
        "facecolor": "white",
        "edgecolor": "#495765"
    },
    medianprops={"color": "#495765", "linewidth": 1.8},
    whiskerprops={"color": "#495765"},
    capprops={"color": "#495765"}
)

# 均值用菱形标记
for pos, value, color in zip(
    positions, values, colors
):
    mean = value.mean()

    ax.scatter(
        pos, mean,
        marker="D", s=55,
        color=color, edgecolor="white",
        linewidth=1, zorder=5
    )

    ax.text(
        pos + 0.35, mean,
        f"{mean:.2f}",
        color=color,
        va="center",
        fontweight="bold"
    )

ax.axhline(
    3, color="#9A6A55",
    linestyle="--", linewidth=1.3,
    label="Threshold = 3"
)

ax.set_xticks(positions)

ax.set_xticklabels([
    f"{d}\n{name}" if font else d
    for d, name in zip(dims, names)
])

ax.set_ylim(0.85, 5.15)
ax.set_xlim(0.5, 3.6)
ax.set_yticks(range(1, 6))

ax.set_ylabel("维度得分" if font else "Dimension score")

ax.set_title(
    "三个连续维度的得分分布" if font
    else "Distribution of Dimension Scores",
    loc="left", fontsize=16,
    fontweight="bold", pad=18
)

ax.grid(axis="y", color="#E5E9ED", linewidth=0.7)
ax.set_axisbelow(True)
ax.legend(loc="lower right", frameon=False)

plt.tight_layout()

save_figure(
    fig,
    "02_dimension_distributions"
)

# 5. Persona平均画像热图
fig2, ax2 = plt.subplots(figsize=(8.5, 5.8))

matrix = profile[dims].to_numpy()

# 暖色表示低于中点，蓝色表示高于中点
cmap = LinearSegmentedColormap.from_list(
    "persona_profile",
    ["#C66B56", "#F7F7F7", "#376FA8"]
)

cmap.set_bad("#E8EAEC")

color_norm = TwoSlopeNorm(
    vmin=1, vcenter=3, vmax=5
)

im = ax2.imshow(
    matrix,
    cmap=cmap,
    norm=color_norm,
    aspect="auto"
)

for i in range(len(profile)):
    for j in range(3):

        val = matrix[i, j]

        label = "—" if np.isnan(val) else f"{val:.2f}"

        ax2.text(
            j, i, label,
            ha="center", va="center",
            fontsize=12,
            fontweight="medium",
            color="white" if (
                not np.isnan(val)
                and abs(val - 3) > 1.25
            ) else "#344653"
        )

ax2.set_yticks(np.arange(len(profile)))

ax2.set_yticklabels([
    f"{code}  (n={n})"
    for code, n in zip(
        profile.index, profile["n"]
    )
])

ax2.set_xticks(range(3))

ax2.set_xticklabels([
    f"{d}\n{name}" if font else d
    for d, name in zip(dims, names)
])

ax2.set_xticks(
    np.arange(-0.5, 3, 1),
    minor=True
)

ax2.set_yticks(
    np.arange(-0.5, len(profile), 1),
    minor=True
)

ax2.grid(which="minor", color="white", linewidth=1.5)
ax2.tick_params(which="both", length=0)

for spine in ax2.spines.values():
    spine.set_visible(False)

ax2.set_title(
    "Persona三维平均画像" if font
    else "Mean Dimension Profiles by Persona",
    loc="left", fontsize=16,
    fontweight="bold", pad=18
)

cbar = fig2.colorbar(
    im, ax=ax2, shrink=0.78,
    pad=0.04, ticks=[1, 2, 3, 4, 5]
)

cbar.set_label(
    "平均得分" if font else "Mean score"
)

cbar.outline.set_visible(False)

plt.tight_layout()

save_figure(
    fig2,
    "02_persona_profile_heatmap"
)

plt.show()