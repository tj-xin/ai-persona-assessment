"""Figures from 06_cfa.py results; no refitting."""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import Ellipse, FancyBboxPatch, FancyArrowPatch
from matplotlib.colors import to_rgba

BASE = Path(__file__).resolve().parent
OUTPUT = BASE / "output"
FIGURES = BASE / "figures"
FIGURES.mkdir(exist_ok=True)

data = pd.read_csv(OUTPUT / "06_cfa_loadings.csv")
phi = pd.read_csv(OUTPUT / "06_cfa_factor_correlations.csv", index_col=0)

fonts = {f.name for f in font_manager.fontManager.ttflist}
chinese = next((f for f in ["Microsoft YaHei", "SimHei",
                            "Noto Sans CJK SC", "PingFang SC"]
                if f in fonts), None)
plt.rcParams.update({
    "font.family": chinese or "DejaVu Sans",
    "font.size": 11, "axes.unicode_minus": False,
    "axes.spines.top": False, "axes.spines.right": False,
    "pdf.fonttype": 42, "savefig.facecolor": "white"
})
colors = ["#376FA8", "#C57F25", "#438D75"]
names = (["AI协作主动性", "AI信息核验倾向", "AI伦理风险审慎倾向"]
         if chinese else ["AI collaboration", "Information verification",
                          "Ethical risk prudence"])


def save(fig, name):
    for ext in ("png", "pdf"):
        fig.savefig(FIGURES / f"{name}.{ext}", dpi=300,
                    bbox_inches="tight", pad_inches=.2)


# Figure 1 — grouped standardized-loading dot plot.
fig, axes = plt.subplots(3, 2, figsize=(8.8, 9.4), sharex="col",
                          gridspec_kw={"width_ratios": [4.1, 1.7]})
fig.subplots_adjust(left=.12, right=.96, top=.91, bottom=.10, wspace=.035, hspace=.13)
fig.suptitle("CFA标准化因子载荷" if chinese else "CFA standardized factor loadings",
             x=.12, ha="left", fontsize=16, fontweight="bold", color="#243746")
for i, (name, color) in enumerate(zip(names, colors)):
    ax, label_ax = axes[i]
    sub = data[data.factor == f"D{i+1}"].reset_index(drop=True)
    y = np.arange(len(sub))
    ax.scatter(sub.loading, y, color=color, s=46, zorder=3)
    for yi, val in zip(y, sub.loading):
        ax.text(val+.007, yi, f"{val:.3f}", color=color, va="center", fontsize=9)
    ax.set_xlim(.55, .87)
    ax.set_ylim(len(sub)-.45, -.55)
    ax.set_yticks(y)
    ax.set_yticklabels(sub.item)
    ax.set_xticks(np.arange(.55, .86, .05))
    ax.grid(axis="x", color="#E2E7EB", lw=.7)
    ax.set_axisbelow(True)
    ax.tick_params(axis="both", length=0)
    ax.spines["left"].set_color("#A6B1B9")
    ax.spines["bottom"].set_color("#A6B1B9")
    if i < 2:
        ax.spines["bottom"].set_visible(False)
        ax.tick_params(labelbottom=False)
    else:
        ax.set_xlabel("标准化因子载荷" if chinese else "Standardized loading")
    label_ax.set_facecolor(to_rgba(color, .08))
    for spine in label_ax.spines.values():
        spine.set_visible(False)
    label_ax.set_xticks([]); label_ax.set_yticks([])
    label_ax.text(.5, .55, f"D{i+1}", transform=label_ax.transAxes,
                  ha="center", va="center", color=color, fontweight="bold", fontsize=13)
    label_ax.text(.5, .39, name, transform=label_ax.transAxes,
                  ha="center", va="center", fontsize=9, color="#243746",
                  wrap=True)
fig.text(.12, .035, "N = 205  |  Python ordinal DWLS (approximate adjustment)",
         fontsize=9, color="#667783")
save(fig, "06_cfa_standardized_loadings")

# Figure 2 — simplified path diagram, with explicit standardized loadings
# and double-headed latent correlations. Residuals omitted for readability.
fig2, ax = plt.subplots(figsize=(15.8, 5.3))
ax.set_xlim(-.7, 23.7); ax.set_ylim(.1, 7.1); ax.axis("off")
centers = [3.5, 11.5, 19.5]
top_y, item_y = 3.75, .77
for i, (cx, color, name) in enumerate(zip(centers, colors, names)):
    sub = data[data.factor == f"D{i+1}"].reset_index(drop=True)
    # Color-coded indicator boxes and fan-out arrows.
    for j, row in sub.iterrows():
        x = i*8+j
        arrow = FancyArrowPatch((cx, top_y-.38), (x, item_y+.28),
                                arrowstyle="-|>", mutation_scale=9,
                                linewidth=.85, color=to_rgba(color, .72),
                                shrinkA=2, shrinkB=1)
        ax.add_patch(arrow)
        # Place the loading close to its indicator for non-overlapping labels.
        t = .83
        lx = (1-t)*cx+t*x
        ly = (1-t)*(top_y-.38)+t*(item_y+.28)
        ax.text(lx, ly+.02, f"{row.loading:.2f}", fontsize=9,
                ha="center", va="center", color=color, zorder=5,
                bbox={"facecolor":"white","edgecolor":"none","pad":1.1,"alpha":.97})
        box = FancyBboxPatch((x-.40,item_y-.25),.8,.5,
                            boxstyle="round,pad=.035,rounding_size=.07",
                            facecolor=to_rgba(color,.10), edgecolor=color,
                            linewidth=1)
        ax.add_patch(box)
        ax.text(x,item_y,row["item"],ha="center",va="center",
                fontsize=9.5,color="#243746",fontweight="medium")
    node = Ellipse((cx,top_y), width=4.9,height=.85,
                   facecolor=color,edgecolor=color,zorder=4)
    ax.add_patch(node)
    ax.text(cx,top_y+.13,f"D{i+1}",ha="center",va="center",
            fontsize=12,color="white",fontweight="bold",zorder=5)
    ax.text(cx,top_y-.14,name,ha="center",va="center",
            fontsize=10,color="white",zorder=5)

# Draw between-factor correlations as curved double-headed arrows.
for i,j,h,rad in [(0,1,4.87,-.22),(1,2,4.87,-.22),(0,2,6.25,-.32)]:
    x1,x2=centers[i],centers[j]
    a=FancyArrowPatch((x1,top_y+.48),(x2,top_y+.48),
                      connectionstyle=f"arc3,rad={rad}",arrowstyle="<->",
                      mutation_scale=10, linewidth=1.35, color="#637381")
    ax.add_patch(a)
    ax.text((x1+x2)/2,h,f"{phi.loc[f'D{i+1}',f'D{j+1}']:.3f}",
            ha="center",va="center",color="#475865",fontsize=10,
            bbox={"facecolor":"white","edgecolor":"none","pad":2})
ax.text(-.45,6.93,"三因子斜交CFA路径图" if chinese else "Correlated three-factor CFA",
        va="top",fontsize=17,color="#243746",fontweight="bold")
ax.text(-.45,.14,
        "N=205  |  Python有序DWLS近似校正；为清晰起见省略残差路径"
        if chinese else "N=205 | Python ordinal DWLS (approximate adjustment); residual paths omitted",
        fontsize=9,color="#667783")
save(fig2,"06_cfa_path_diagram")
plt.show()
