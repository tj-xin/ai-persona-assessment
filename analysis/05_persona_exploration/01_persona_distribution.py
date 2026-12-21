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

OUTPUT.mkdir(exist_ok=True)
FIGURES.mkdir(exist_ok=True)

df = pd.read_csv(
    ROOT / "data/processed/cleaned_responses.csv"
)

# 1. Persona映射
persona_map = {
    "HHH": "理性掌舵者",
    "HHL": "深度探索者",
    "HLH": "稳健创造者",
    "HLL": "灵感驱动者",
    "LHH": "审慎观察者",
    "LHL": "独立思考者",
    "LLH": "边界守护者",
    "LLL": "随性体验者"
}

# 2. 重新计算三个维度得分
dimensions = {
    "D1": [f"Q{i:02d}" for i in range(1, 9)],
    "D2": [f"Q{i:02d}" for i in range(9, 17)],
    "D3": [f"Q{i:02d}" for i in range(17, 25)]
}

for dim, items in dimensions.items():
    recalculated = df[items].mean(axis=1)
    assert np.allclose(recalculated, df[dim])

# 3. 重新生成Persona代码
codes = np.where(
    df[["D1", "D2", "D3"]] > 3,
    "H", "L"
)

recalculated_codes = pd.Series(
    ["".join(row) for row in codes],
    index=df.index
)

assert recalculated_codes.eq(df["persona_code"]).all()
assert recalculated_codes.map(persona_map).eq(
    df["persona_name"]
).all()

# 4. 统计八类Persona
counts = recalculated_codes.value_counts().reindex(
    persona_map.keys(),
    fill_value=0
)

result = pd.DataFrame({
    "persona_code": counts.index,
    "persona_name": counts.index.map(persona_map),
    "frequency": counts.values,
    "proportion": counts.values / len(df)
})

result = result.sort_values(
    "frequency",
    ascending=False,
    kind="stable"
).reset_index(drop=True)

print("有效样本量：", len(df))
print("Persona分类复核：全部一致")
print("\nPersona频数与比例：")
print(result.round(4).to_string(index=False))

result.to_csv(
    OUTPUT / "01_persona_distribution.csv",
    index=False,
    encoding="utf-8-sig"
)

# 5. 图形风格设置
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
    "axes.spines.left": False,
    "pdf.fonttype": 42,
    "savefig.facecolor": "white"
})

# 6. 绘制Persona分布图
fig, ax = plt.subplots(figsize=(9, 5.8))

y = np.arange(len(result))

labels = [
    f"{name}  ({code})" if font else code
    for name, code in zip(
        result["persona_name"],
        result["persona_code"]
    )
]

colors = [
    "#245B83" if code == "HHH"
    else "#8FB4CD"
    for code in result["persona_code"]
]

ax.barh(
    y,
    result["proportion"],
    height=0.60,
    color=colors
)

# 标注频数和比例
for i, row in result.iterrows():
    ax.text(
        row["proportion"] + 0.009,
        i,
        f'{row["frequency"]}  ({row["proportion"]:.1%})',
        va="center",
        fontsize=10,
        color="#344653"
    )

ax.set_yticks(y)
ax.set_yticklabels(labels)
ax.invert_yaxis()

ax.set_xlim(
    0, result["proportion"].max() + 0.15
)

ax.xaxis.set_major_formatter(PercentFormatter(1))
ax.set_xlabel("样本比例" if font else "Proportion")

ax.set_title(
    "AI Persona类别分布" if font
    else "AI Persona Distribution",
    loc="left",
    fontsize=17,
    fontweight="bold",
    pad=24
)

ax.grid(
    axis="x",
    color="#E5E9ED",
    linewidth=0.8
)

ax.set_axisbelow(True)
ax.tick_params(axis="y", length=0)
ax.spines["bottom"].set_color("#B0BAC2")

fig.text(
    0.97, 0.02,
    "N = 205  |  Threshold = 3",
    ha="right",
    fontsize=10,
    color="#75838E"
)

plt.tight_layout(rect=[0, 0.05, 1, 1])

for ext in ["png", "pdf"]:
    fig.savefig(
        FIGURES / f"01_persona_distribution.{ext}",
        dpi=300,
        bbox_inches="tight"
    )

plt.show()