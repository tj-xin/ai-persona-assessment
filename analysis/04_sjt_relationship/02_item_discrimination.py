from pathlib import Path
import pandas as pd

# 路径配置
ROOT = Path(__file__).resolve().parents[2]
DATA_PATH = ROOT / "data/processed/cleaned_responses.csv"
OUTPUT_DIR = Path(__file__).resolve().parent / "results"
OUTPUT_DIR.mkdir(exist_ok=True)

# 读取数据
df = pd.read_csv(DATA_PATH)
items = [f"Q{i}_score" for i in range(25, 30)]
scores = df[items]

results = []

for item in items:
    x = scores[item]
    rest = scores.drop(columns=item).sum(axis=1)

    # 校正点二列相关
    r_pb = x.corr(rest)

    # 高低27%分组，保留分界处同分被试
    low_cut = rest.quantile(0.27)
    high_cut = rest.quantile(0.73)

    if low_cut < high_cut:
        low = x[rest <= low_cut]
        high = x[rest >= high_cut]

        p_l = low.mean()
        p_h = high.mean()
        discrimination = p_h - p_l
        n_l, n_h = len(low), len(high)
    else:
        p_l = p_h = discrimination = float("nan")
        n_l = n_h = 0

    results.append({
        "项目": item.replace("_score", ""),
        "校正点二列相关": r_pb,
        "高分组人数": n_h,
        "低分组人数": n_l,
        "高分组正确率": p_h,
        "低分组正确率": p_l,
        "区分度": discrimination
    })

results = pd.DataFrame(results)

# 导出结果
results.to_csv(
    OUTPUT_DIR / "item_discrimination.csv",
    index=False,
    encoding="utf-8-sig"
)

print(results.round(3).to_string(index=False))