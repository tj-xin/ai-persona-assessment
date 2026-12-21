from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.ticker import PercentFormatter

BASE = Path(__file__).resolve().parent
ROOT = BASE.parents[1]
OUTPUT = BASE / "output"
FIGURES = BASE / "figures"

df = pd.read_csv(
    ROOT / "data/processed/cleaned_responses.csv"
)

dims = ["D1", "D2", "D3"]
X = df[dims].to_numpy()
n = len(X)

persona_order = [
    "HHH", "HHL", "HLH", "HLL",
    "LHH", "LHL", "LLH", "LLL"
]


# 1. Persona分类函数
def classify(X, threshold):
    labels = np.where(X > threshold, "H", "L")
    return np.array(["".join(row) for row in labels])


baseline = classify(X, 3)

assert np.array_equal(
    baseline,
    df["persona_code"].to_numpy()
)

# 2. 阈值附近的样本比例
near = np.abs(X - 3) <= 0.25

near_result = pd.DataFrame({
    "dimension": dims,
    "near_threshold_n": near.sum(axis=0),
    "near_threshold_proportion": near.mean(axis=0),
    "exactly_3_n": (X == 3).sum(axis=0)
})

print("阈值附近样本分布（2.75～3.25）：")
print(near_result.round(3).to_string(index=False))

print("\n至少一个维度接近阈值的人数：",
      near.any(axis=1).sum())

print("占比：",
      round(near.any(axis=1).mean(), 3))

near_result.to_csv(
    OUTPUT / "03_near_threshold.csv",
    index=False,
    encoding="utf-8-sig"
)

# 3. 不同阈值下的分类稳定性
thresholds = np.arange(2.5, 3.501, 0.125)

results = []

for threshold in thresholds:

    new_codes = classify(X, threshold)
    changed = new_codes != baseline

    counts = pd.Series(
        new_codes
    ).value_counts().reindex(
        persona_order,
        fill_value=0
    )

    record = {
        "threshold": threshold,
        "changed_n": changed.sum(),
        "changed_proportion": changed.mean(),
        "agreement": 1 - changed.mean()
    }

    for code in persona_order:
        record[f"{code}_n"] = counts[code]
        record[f"{code}_proportion"] = counts[code] / n

    results.append(record)

result = pd.DataFrame(results)

print("\n不同阈值下的Persona分类变化：")
print(result[[
    "threshold",
    "changed_n",
    "changed_proportion",
    "agreement"
]].round(4).to_string(index=False))

print("\n不同阈值下的类别人数：")
print(result[
    ["threshold"] +
    [f"{code}_n" for code in persona_order]
].to_string(index=False))

result.to_csv(
    OUTPUT / "03_threshold_sensitivity.csv",
    index=False,
    encoding="utf-8-sig"
)

# 4. 图形设置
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

# 5. 阈值敏感性组合图
fig, axes = plt.subplots(
    2, 1,
    figsize=(10, 8.4),
    sharex=True,
    gridspec_kw={"height_ratios": [1, 1.5]}
)

# A. 分类改变比例
ax = axes[0]

ax.plot(
    result["threshold"],
    result["changed_proportion"],
    color="#376FA8",
    marker="o",
    linewidth=2,
    markersize=6
)

ax.axvline(
    3, color="#AAAAAA",
    linestyle="--", linewidth=1
)

for _, row in result.iterrows():
    ax.annotate(
        f'{row["changed_proportion"]:.1%}',
        (row["threshold"], row["changed_proportion"]),
        xytext=(0, 9),
        textcoords="offset points",
        ha="center",
        fontsize=9,
        color="#376FA8"
    )

ax.set_ylim(-0.015, 0.35)

ax.yaxis.set_major_formatter(
    PercentFormatter(1)
)

ax.set_ylabel(
    "标签改变比例" if font else "Changed proportion"
)

ax.set_title(
    "A. Persona分类稳定性" if font
    else "A. Classification Stability",
    loc="left",
    fontsize=14,
    fontweight="bold"
)

ax.grid(axis="y", color="#E5E9ED", linewidth=0.7)
ax.set_axisbelow(True)

# B. 八类Persona构成变化
ax = axes[1]

colors = [
    "#245B83", "#87B4D1",
    "#438D75", "#A8CFC0",
    "#C57F25", "#E8BD82",
    "#8B79A8", "#C9C0D8"
]

bottom = np.zeros(len(result))

for code, color in zip(persona_order, colors):

    values = result[f"{code}_proportion"].to_numpy()

    ax.bar(
        result["threshold"],
        values,
        bottom=bottom,
        width=0.095,
        color=color,
        edgecolor="white",
        linewidth=0.6,
        label=code
    )

    bottom += values

ax.axvline(
    3, color="#666666",
    linestyle="--", linewidth=1
)

ax.set_ylim(0, 1)

ax.yaxis.set_major_formatter(
    PercentFormatter(1)
)

ax.set_xticks(thresholds)

ax.set_xticklabels([
    f"{t:.3f}".rstrip("0").rstrip(".")
    for t in thresholds
])

ax.set_xlabel(
    "分类阈值" if font else "Classification threshold"
)

ax.set_ylabel(
    "类别构成比例" if font else "Persona proportion"
)

ax.set_title(
    "B. 不同阈值下的Persona类别分布" if font
    else "B. Persona Distribution by Threshold",
    loc="left",
    fontsize=14,
    fontweight="bold"
)

ax.legend(
    loc="upper center",
    bbox_to_anchor=(0.5, -0.18),
    ncol=4,
    frameon=False
)

fig.subplots_adjust(
    left=0.12,
    right=0.97,
    top=0.94,
    bottom=0.17,
    hspace=0.32
)

for ext in ["png", "pdf"]:
    fig.savefig(
        FIGURES / f"03_threshold_sensitivity.{ext}",
        dpi=300,
        bbox_inches="tight"
    )

plt.show()