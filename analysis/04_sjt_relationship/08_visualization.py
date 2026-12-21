from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

RESULTS = Path(__file__).resolve().parent / "results"
FIGURES = RESULTS / "figures"
FIGURES.mkdir(exist_ok=True)

# 绘图风格
plt.rcParams.update({
    "font.sans-serif": ["Microsoft YaHei", "SimHei"],
    "axes.unicode_minus": False,
    "font.size": 11,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "savefig.dpi": 300
})

BLUE = "#416D9C"
GREEN = "#609B8D"


# 图1：项目难度与区分度
difficulty = pd.read_csv(RESULTS / "item_difficulty.csv")
discrimination = pd.read_csv(RESULTS / "item_discrimination.csv")

x = np.arange(len(difficulty))
width = 0.32

fig, ax = plt.subplots(figsize=(7, 4))

b1 = ax.bar(
    x - width / 2,
    difficulty["难度指标"],
    width, label="难度指标", color=BLUE
)

b2 = ax.bar(
    x + width / 2,
    discrimination["校正点二列相关"],
    width, label="校正点二列相关", color=GREEN
)

ax.bar_label(b1, fmt="%.3f", padding=3)
ax.bar_label(b2, fmt="%.3f", padding=3)
ax.set_xticks(x, difficulty["项目"])
ax.set_ylim(0, 1)
ax.set_xlabel("项目")
ax.set_ylabel("指标值")
ax.legend(frameon=False)

fig.tight_layout()
fig.savefig(FIGURES / "item_quality.png")
plt.close(fig)


# 图2：SJT总分分布
distribution = pd.read_csv(RESULTS / "sjt_distribution.csv")

fig, ax = plt.subplots(figsize=(7, 4))

bars = ax.bar(
    distribution["总分"],
    distribution["人数"],
    width=0.65, color=BLUE
)

ax.bar_label(bars, padding=3)
ax.set_xticks(range(6))
ax.set_xlabel("SJT总分")
ax.set_ylabel("人数")
ax.set_ylim(0, distribution["人数"].max() * 1.18)

fig.tight_layout()
fig.savefig(FIGURES / "sjt_distribution.png")
plt.close(fig)


# 图3：有序Logistic回归森林图
regression = pd.read_csv(
    RESULTS / "ordinal_regression.csv"
)

or_value = regression["OR"]
lower = regression["OR_CI下限"]
upper = regression["OR_CI上限"]

fig, ax = plt.subplots(figsize=(7, 3.5))

ax.errorbar(
    or_value,
    np.arange(len(regression)),
    xerr=[or_value - lower, upper - or_value],
    fmt="o",
    color=BLUE,
    capsize=4,
    markersize=7
)

ax.axvline(1, color="gray", linestyle="--")
ax.set_xscale("log")
ax.set_yticks(
    np.arange(len(regression)),
    ["AI协作主动性", "AI信息核验倾向", "AI伦理风险审慎倾向"]
)
ax.invert_yaxis()
ax.set_xlabel("OR及95%置信区间")
ax.set_xticks([0.6, 0.8, 1.0, 1.2, 1.4])
ax.set_xticklabels(["0.6", "0.8", "1.0", "1.2", "1.4"])

fig.tight_layout()
fig.savefig(FIGURES / "ordinal_regression_forest.png")
plt.close(fig)

print("三张统计图已生成：", FIGURES)