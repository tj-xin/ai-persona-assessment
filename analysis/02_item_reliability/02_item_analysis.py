
from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt

# 1. 路径设置
ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data/processed/cleaned_responses.csv"
OUTPUT = Path(__file__).resolve().parent / "output"
FIGURES = Path(__file__).resolve().parent / "figures"

df = pd.read_csv(DATA)

# 2. 维度划分
dimensions = {
    "D1": [f"Q{i:02d}" for i in range(1, 9)],
    "D2": [f"Q{i:02d}" for i in range(9, 17)],
    "D3": [f"Q{i:02d}" for i in range(17, 25)]
}

# 3. 计算各题 CITC
results = []

for dim, questions in dimensions.items():
    for q in questions:
        other_items = [item for item in questions if item != q]
        remaining_score = df[other_items].sum(axis=1)

        citc = df[q].corr(remaining_score)

        results.append({
            "dimension": dim,
            "item": q,
            "CITC": citc,
            "flag": citc < 0.30
        })

result = pd.DataFrame(results)

# 4. 输出并保存结果
print(result.round(3).to_string(index=False))

print("\n各维度 CITC 范围：")
print(result.groupby("dimension")["CITC"]
      .agg(["min", "max"]).round(3))

print("\nCITC 低于 0.30 的题目数：",
      result["flag"].sum())

result.to_csv(
    OUTPUT / "02_item_analysis.csv",
    index=False,
    encoding="utf-8-sig"
)

# 5. 绘制 CITC 条形图
colors = {
    "D1": "#356B93",
    "D2": "#519687",
    "D3": "#D39B58"
}

fig, ax = plt.subplots(figsize=(9, 9))

ax.barh(
    result["item"],
    result["CITC"],
    color=result["dimension"].map(colors),
    height=0.7
)

ax.axvline(
    0.30,
    color="red",
    linestyle="--",
    label="Reference = 0.30"
)

ax.axhline(7.5, color="gray", linestyle="--", linewidth=0.8)
ax.axhline(15.5, color="gray", linestyle="--", linewidth=0.8)

for i, value in enumerate(result["CITC"]):
    ax.text(value + 0.01, i, f"{value:.3f}", va="center")

ax.invert_yaxis()
ax.set_xlim(0, 1)
ax.set_xlabel("Corrected Item-Total Correlation")
ax.set_title("Corrected Item-Total Correlations")
ax.legend(loc="lower right")

plt.tight_layout()
plt.savefig(
    FIGURES / "02_citc.png",
    dpi=300,
    bbox_inches="tight"
)
plt.show()