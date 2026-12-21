from pathlib import Path
import pandas as pd

# 路径配置
ROOT = Path(__file__).resolve().parents[2]
DATA_PATH = ROOT / "data/processed/cleaned_responses.csv"
OUTPUT_DIR = Path(__file__).resolve().parent / "results"
OUTPUT_DIR.mkdir(exist_ok=True)

df = pd.read_csv(DATA_PATH)

# 正式答案
answer_key = dict(zip(
    [f"Q{i}" for i in range(25, 30)],
    "BABDD"
))

scores = df[[f"{q}_score" for q in answer_key]]
results = []

for q, correct in answer_key.items():

    # 排除当前题后的总分
    rest = scores.drop(columns=f"{q}_score").sum(axis=1)

    # 与区分度分析保持相同分组规则
    low_cut = rest.quantile(0.27)
    high_cut = rest.quantile(0.73)

    low = df.loc[rest <= low_cut, q]
    high = df.loc[rest >= high_cut, q]

    for option in "ABCD":
        selected = df[q] == option

        overall_rate = selected.mean()

        if low_cut < high_cut:
            low_rate = (low == option).mean()
            high_rate = (high == option).mean()
        else:
            low_rate = high_rate = float("nan")

        results.append({
            "项目": q,
            "选项": option,
            "选项类型": "正确选项" if option == correct else "干扰项",
            "选择人数": selected.sum(),
            "总体选择率": overall_rate,
            "高分组选择率": high_rate,
            "低分组选择率": low_rate,
            "选择率差值": high_rate - low_rate
        })

results = pd.DataFrame(results)

results.to_csv(
    OUTPUT_DIR / "distractor_analysis.csv",
    index=False,
    encoding="utf-8-sig"
)

print(results.round(3).to_string(index=False))