from pathlib import Path
import pandas as pd

# 路径配置
ROOT = Path(__file__).resolve().parents[2]
DATA_PATH = ROOT / "data/processed/cleaned_responses.csv"
OUTPUT_DIR = Path(__file__).resolve().parent / "results"
OUTPUT_DIR.mkdir(exist_ok=True)

# 读取数据
df = pd.read_csv(DATA_PATH)

# 提取SJT五道题的得分
items = [f"Q{i}_score" for i in range(25, 30)]
scores = df[items]

# 检查计分数据
assert not scores.isna().any().any()
assert scores.isin([0, 1]).all().all()

# 计算项目难度
results = pd.DataFrame({
    "项目": [f"Q{i}" for i in range(25, 30)],
    "答对人数": scores.sum().values,
    "答错人数": (1 - scores).sum().values,
    "难度指标": scores.mean().values
})

# 导出结果
results.to_csv(
    OUTPUT_DIR / "item_difficulty.csv",
    index=False,
    encoding="utf-8-sig"
)

print(results.round(3).to_string(index=False))