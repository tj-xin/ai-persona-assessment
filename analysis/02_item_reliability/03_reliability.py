
from pathlib import Path
import pandas as pd
import numpy as np
from factor_analyzer import FactorAnalyzer

# 1. 路径设置与数据读取
ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data/processed/cleaned_responses.csv"
OUTPUT = Path(__file__).resolve().parent / "output"

df = pd.read_csv(DATA)

dimensions = {
    "D1": [f"Q{i:02d}" for i in range(1, 9)],
    "D2": [f"Q{i:02d}" for i in range(9, 17)],
    "D3": [f"Q{i:02d}" for i in range(17, 25)]
}

# 2. Cronbach's alpha
def cronbach_alpha(X):
    k = X.shape[1]

    item_var = X.var(axis=0, ddof=1).sum()
    total_var = X.sum(axis=1).var(ddof=1)

    return k / (k - 1) * (1 - item_var / total_var)


# 3. McDonald's omega
def mcdonald_omega(X):
    fa = FactorAnalyzer(
        n_factors=1,
        method="ml",
        rotation=None
    )

    fa.fit(X)

    loadings = fa.loadings_.flatten()
    uniqueness = fa.get_uniquenesses()

    common_var = np.sum(loadings) ** 2
    error_var = np.sum(uniqueness)

    return common_var / (common_var + error_var)


# 4. 分维度计算信度
results = []

for dim, questions in dimensions.items():
    X = df[questions]

    results.append({
        "dimension": dim,
        "n": len(X),
        "n_items": len(questions),
        "alpha": cronbach_alpha(X),
        "omega": mcdonald_omega(X)
    })

result = pd.DataFrame(results)

# 5. 输出结果
print("\n各维度内部一致性信度：")
print(result.round(3).to_string(index=False))

result.to_csv(
    OUTPUT / "03_reliability.csv",
    index=False,
    encoding="utf-8-sig"
)


# 6. 逐题删除后的信度分析
deleted_results = []

for dim, questions in dimensions.items():
    X = df[questions]

    alpha_original = cronbach_alpha(X)
    omega_original = mcdonald_omega(X)

    for q in questions:
        X_deleted = X.drop(columns=q)

        alpha_deleted = cronbach_alpha(X_deleted)
        omega_deleted = mcdonald_omega(X_deleted)

        deleted_results.append({
            "dimension": dim,
            "item": q,
            "alpha_deleted": alpha_deleted,
            "omega_deleted": omega_deleted,
            "delta_alpha": alpha_deleted - alpha_original,
            "delta_omega": omega_deleted - omega_original
        })

deleted_result = pd.DataFrame(deleted_results)

print("\n删除项目后的信度变化：")
print(deleted_result.round(3).to_string(index=False))

print("\n删除后 alpha 提高的题目数：",
      (deleted_result["delta_alpha"] > 0).sum())

print("删除后 omega 提高的题目数：",
      (deleted_result["delta_omega"] > 0).sum())

deleted_result.to_csv(
    OUTPUT / "03_reliability_if_deleted.csv",
    index=False,
    encoding="utf-8-sig"
)


# 7. 绘制删题后的信度变化
import matplotlib.pyplot as plt

FIGURES = Path(__file__).resolve().parent / "figures"
FIGURES.mkdir(exist_ok=True)

fig, ax = plt.subplots(figsize=(9, 10))

y = np.arange(len(deleted_result))
height = 0.35

ax.barh(
    y - height / 2,
    deleted_result["delta_alpha"],
    height=height,
    color="#356B93",
    label="Cronbach's alpha"
)

ax.barh(
    y + height / 2,
    deleted_result["delta_omega"],
    height=height,
    color="#D39B58",
    label="McDonald's omega"
)

ax.set_yticks(y)
ax.set_yticklabels(deleted_result["item"])

ax.axvline(0, color="black", linewidth=1)
ax.axhline(7.5, color="gray", linestyle="--", linewidth=0.8)
ax.axhline(15.5, color="gray", linestyle="--", linewidth=0.8)

ax.invert_yaxis()
ax.set_xlim(-0.04, 0.005)
ax.set_xlabel("Change in Reliability")
ax.set_title("Reliability Change After Item Deletion")
ax.legend(loc="upper left")

plt.tight_layout()
plt.savefig(
    FIGURES / "03_reliability_if_deleted.png",
    dpi=300,
    bbox_inches="tight"
)
plt.show()