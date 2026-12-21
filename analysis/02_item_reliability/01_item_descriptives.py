
from pathlib import Path
import pandas as pd
import numpy as np

# 1. 路径设置
ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data/processed/cleaned_responses.csv"
OUTPUT = Path(__file__).resolve().parent / "output"
OUTPUT.mkdir(exist_ok=True)

# 2. 读取清洗后的数据
df = pd.read_csv(DATA)

dimensions = {
    "D1": [f"Q{i:02d}" for i in range(1, 9)],
    "D2": [f"Q{i:02d}" for i in range(9, 17)],
    "D3": [f"Q{i:02d}" for i in range(17, 25)]
}

items = [q for dim in dimensions.values() for q in dim]
X = df[items]

assert X.notna().all().all()
assert X.isin(range(1, 6)).all().all()

print(f"有效样本量：{len(df)}")

# 3. 逐题描述性统计与作答分布
results = []

for dim, questions in dimensions.items():
    for q in questions:
        x = df[q]
        mean = x.mean()
        sd = x.std(ddof=1)
        p = x.value_counts(normalize=True)

        results.append({
            "dimension": dim,
            "item": q,
            "mean": mean,
            "sd": sd,
            "median": x.median(),
            "skewness": ((x - mean) ** 3).mean() / sd ** 3,
            "kurtosis": ((x - mean) ** 4).mean() / sd ** 4 - 3,
            **{
                f"p{i}": p.get(i, 0)
                for i in range(1, 6)
            },
            "floor": p.get(1, 0),
            "ceiling": p.get(5, 0)
        })

result = pd.DataFrame(results)

# 4. 输出结果
print("\n项目描述性统计：")
print(result.round(3).to_string(index=False))

# 5. 地板效应与天花板效应
print("\n地板效应预警题数：",
      (result["floor"] >= 0.15).sum())

print("天花板效应预警题数：",
      (result["ceiling"] >= 0.15).sum())

# 6. 保存统计结果
result.to_csv(
    OUTPUT / "01_item_descriptives.csv",
    index=False,
    encoding="utf-8-sig"
)


import matplotlib.pyplot as plt

FIGURES = Path(__file__).resolve().parent / "figures"
FIGURES.mkdir(exist_ok=True)

fig, ax = plt.subplots(figsize=(10, 9))

colors = ["#B44B4B", "#E5A29A", "#DDDDDD",
          "#91B8D0", "#356B93"]

left = np.zeros(len(result))

for i in range(1, 6):
    values = result[f"p{i}"].to_numpy() * 100

    ax.barh(
        result["item"],
        values,
        left=left,
        color=colors[i - 1],
        label=str(i),
        height=0.75
    )

    left += values

ax.axhline(7.5, color="gray", linestyle="--", linewidth=0.8)
ax.axhline(15.5, color="gray", linestyle="--", linewidth=0.8)

ax.invert_yaxis()
ax.set_xlim(0, 100)
ax.set_xlabel("Response percentage (%)")
ax.set_title("Item Response Distribution")
ax.legend(
    title="Score",
    loc="upper center",
    bbox_to_anchor=(0.5, -0.07),
    ncol=5,
    frameon=False
)

plt.tight_layout()
plt.savefig(
    FIGURES / "01_response_distribution.png",
    dpi=300,
    bbox_inches="tight"
)
plt.show()