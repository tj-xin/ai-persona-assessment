from pathlib import Path
import pandas as pd

# 路径配置
ROOT = Path(__file__).resolve().parents[2]
DATA_PATH = ROOT / "data/processed/cleaned_responses.csv"
OUTPUT_DIR = Path(__file__).resolve().parent / "results"
OUTPUT_DIR.mkdir(exist_ok=True)

df = pd.read_csv(DATA_PATH)
items = [f"Q{i}_score" for i in range(25, 30)]
scores = df[items]

# 计算KR-20
def kr20(data):
    k = data.shape[1]
    p = data.mean()
    total_var = data.sum(axis=1).var(ddof=0)

    if total_var == 0:
        return float("nan")

    return k / (k - 1) * (
        1 - (p * (1 - p)).sum() / total_var
    )

# SJT总分分布
total = scores.sum(axis=1)
frequency = total.value_counts().reindex(range(6), fill_value=0)

distribution = pd.DataFrame({
    "总分": frequency.index,
    "人数": frequency.values,
    "比例": frequency.values / len(total)
})

# 描述性统计与信度
summary = pd.DataFrame({
    "样本量": [len(total)],
    "题目数量": [len(items)],
    "均值": [total.mean()],
    "标准差": [total.std()],
    "中位数": [total.median()],
    "偏度": [total.skew()],
    "峰度": [total.kurt()],
    "KR-20": [kr20(scores)]
})

# 删除各题后的信度
deleted = pd.DataFrame({
    "删除项目": [q.replace("_score", "") for q in items],
    "删除后KR-20": [
        kr20(scores.drop(columns=q))
        for q in items
    ]
})

# 导出结果
for name, table in [
    ("sjt_distribution", distribution),
    ("sjt_reliability", summary),
    ("sjt_item_deleted", deleted)
]:
    table.to_csv(
        OUTPUT_DIR / f"{name}.csv",
        index=False,
        encoding="utf-8-sig"
    )

    print(f"\n{name}")
    print(table.round(3).to_string(index=False))