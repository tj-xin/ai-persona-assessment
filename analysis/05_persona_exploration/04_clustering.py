from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm
from matplotlib.ticker import PercentFormatter
from sklearn.preprocessing import StandardScaler
from sklearn.cluster import KMeans
from sklearn.metrics import (silhouette_score, calinski_harabasz_score,
                             davies_bouldin_score, adjusted_rand_score,
                             normalized_mutual_info_score)
from sklearn.decomposition import PCA

BASE = Path(__file__).resolve().parent
ROOT = BASE.parents[1]
OUTPUT, FIGURES = BASE / "output", BASE / "figures"
OUTPUT.mkdir(exist_ok=True)
FIGURES.mkdir(exist_ok=True)
DIMS = ["D1", "D2", "D3"]
ORDER = ["HHH","HHL","HLH","HLL","LHH","LHL","LLH","LLL"]
df = pd.read_csv(ROOT / "data/processed/cleaned_responses.csv")
X_raw = df[DIMS].to_numpy()
scaler = StandardScaler()
X = scaler.fit_transform(X_raw)
n = len(X)

# 1. Compare candidate K; use silhouette as the primary exploratory criterion.
models, rows = {}, []
for k in range(2,9):
    model = KMeans(n_clusters=k, random_state=20261221, n_init=50).fit(X)
    lab = model.labels_
    models[k] = model
    rows.append(dict(k=k, inertia=model.inertia_,
        silhouette=silhouette_score(X,lab),
        calinski_harabasz=calinski_harabasz_score(X,lab),
        davies_bouldin=davies_bouldin_score(X,lab),
        smallest_cluster=np.bincount(lab,minlength=k).min()))
selection = pd.DataFrame(rows)
best_k = int(selection.loc[selection.silhouette.idxmax(),"k"])
model = models[best_k]
print("K comparison:\n", selection.round(3).to_string(index=False))
print("\nSelected K by silhouette:",best_k)
selection.to_csv(OUTPUT/"04_cluster_selection.csv",index=False)

# 2. Reorder cluster identifiers by raw center averages only for presentation.
centers = scaler.inverse_transform(model.cluster_centers_)
order = np.argsort(-centers.mean(axis=1),kind="stable")
mapping = {old:f"C{i+1}" for i,old in enumerate(order)}
df["cluster"] = [mapping[k] for k in model.labels_]
cs = [f"C{i+1}" for i in range(best_k)]
profiles = df.groupby("cluster")[DIMS].mean().reindex(cs)
profiles.insert(0,"n",df.cluster.value_counts().reindex(cs))
profiles.insert(1,"proportion",profiles.n/n)
cross = pd.crosstab(df.cluster,df.persona_code).reindex(index=cs,columns=ORDER,fill_value=0)
props = cross.div(cross.sum(axis=1),axis=0)
ari = adjusted_rand_score(df.persona_code,df.cluster)
nmi = normalized_mutual_info_score(df.persona_code,df.cluster)
print("\nCluster profiles:\n",profiles.round(3).to_string())
print("\nCluster x Persona:\n",cross.to_string())
print(f"\nARI={ari:.3f}; NMI={nmi:.3f}")
profiles.to_csv(OUTPUT/"04_cluster_profiles.csv")
cross.to_csv(OUTPUT/"04_cluster_persona_counts.csv")
props.to_csv(OUTPUT/"04_cluster_persona_proportions.csv")
pd.DataFrame([dict(k=best_k,silhouette=selection.silhouette.max(),ARI=ari,NMI=nmi)]).to_csv(OUTPUT/"04_clustering_summary.csv",index=False)
df[["id",*DIMS,"persona_code","cluster"]].to_csv(OUTPUT/"04_cluster_assignments.csv",index=False)

# 3. Graphical theme.
fonts = {f.name for f in font_manager.fontManager.ttflist}
font = next((f for f in ["Microsoft YaHei","SimHei","Noto Sans CJK SC"] if f in fonts),None)
def tr(zh,en): return zh if font else en
plt.rcParams.update({"font.family":font or "DejaVu Sans","font.size":11,
    "axes.unicode_minus":False,"axes.spines.top":False,
    "axes.spines.right":False,"pdf.fonttype":42,"savefig.facecolor":"white"})
palette = ["#376FA8","#C57F25","#438D75","#8778A6","#BD705E","#527A83","#A4A14F","#9A8890"]
pc_colors = ["#245B83","#87B4D1","#438D75","#A8CFC0","#C57F25","#E8BD82","#8B79A8","#C9C0D8"]
def save(fig,name):
    for ext in ["png","pdf"]:
        fig.savefig(FIGURES/f"{name}.{ext}",dpi=300,bbox_inches="tight",pad_inches=.2)

# Figure 1. Selection diagnostics.
fig, axes = plt.subplots(1,2,figsize=(11.5,4.7))
for ax,key,title,ylabel in [
    (axes[0],"silhouette",tr("A. 轮廓系数","A. Silhouette score"),tr("轮廓系数","Silhouette score")),
    (axes[1],"inertia",tr("B. 簇内平方和","B. Within-cluster sum of squares"),tr("簇内平方和","Within-cluster sum of squares"))]:
    x,y = selection.k,selection[key]
    ax.plot(x,y,marker="o",color="#376FA8",lw=1.8,ms=5)
    v = selection.loc[selection.k==best_k,key].iloc[0]
    ax.scatter(best_k,v,color="#C57F25",s=70,zorder=5,edgecolor="white")
    ax.axvline(best_k,color="#C57F25",linestyle=":",lw=1.2)
    if key=="silhouette":
        ax.annotate(f"K={best_k}: {v:.3f}",(best_k,v),xytext=(12,13),
                    textcoords="offset points",fontsize=10,color="#A9651B",fontweight="bold")
        ax.set_ylim(min(y)-.015,max(y)+.035)
    ax.set_xticks(range(2,9))
    ax.set_xlabel(tr("聚类数量 K","Number of clusters K"))
    ax.set_ylabel(ylabel)
    ax.set_title(title,loc="left",fontsize=14,fontweight="bold",pad=13)
    ax.grid(axis="y",color="#E4E9ED",lw=.7)
    ax.set_axisbelow(True)
fig.tight_layout()
save(fig,"04_cluster_selection")

# Figure 2. PCA projection (for display only) and cluster mean profiles.
fig2,(ax,ax2)=plt.subplots(1,2,figsize=(12.5,5.5),gridspec_kw={"width_ratios":[1.25,1]})
pca=PCA(n_components=2)
points=pca.fit_transform(X)
pc_centers=pca.transform(model.cluster_centers_)
for i,c in enumerate(cs):
    mask=df.cluster.eq(c).to_numpy()
    ax.scatter(points[mask,0],points[mask,1],s=27,alpha=.67,color=palette[i],
               label=f"{c} (n={mask.sum()})",edgecolors="white",linewidths=.25)
    ax.scatter(*pc_centers[order[i]],marker="D",s=105,color=palette[i],
               edgecolor="#243746",linewidth=.9,zorder=5)
ax.axhline(0,color="#DCE2E5",lw=.8)
ax.axvline(0,color="#DCE2E5",lw=.8)
ax.set_xlabel(f"PC1 ({pca.explained_variance_ratio_[0]:.1%})")
ax.set_ylabel(f"PC2 ({pca.explained_variance_ratio_[1]:.1%})")
ax.set_title(tr("A. 聚类样本分布（PCA投影）","A. Clusters (PCA projection)"),
             loc="left",fontsize=14,fontweight="bold",pad=13)
ax.legend(frameon=False,loc="best",fontsize=9)
matrix=profiles[DIMS].to_numpy()
cmap=LinearSegmentedColormap.from_list("profile",["#C66B56","#F7F7F7","#376FA8"])
im=ax2.imshow(matrix,aspect="auto",cmap=cmap,norm=TwoSlopeNorm(vmin=1,vcenter=3,vmax=5))
for i in range(best_k):
    for j in range(3):
        val=matrix[i,j]
        ax2.text(j,i,f"{val:.2f}",ha="center",va="center",
                 color="white" if abs(val-3)>1.25 else "#344653",fontsize=12)
ax2.set_xticks(range(3),DIMS)
ax2.set_yticks(range(best_k),[f"{c} (n={int(profiles.loc[c,'n'])})" for c in cs])
ax2.set_xticks(np.arange(-.5,3,1),minor=True)
ax2.set_yticks(np.arange(-.5,best_k,1),minor=True)
ax2.grid(which="minor",color="white",lw=1.4)
ax2.tick_params(which="both",length=0)
for sp in ax2.spines.values(): sp.set_visible(False)
ax2.set_title(tr("B. 聚类平均画像（原始得分）","B. Mean profiles (raw scores)"),
              loc="left",fontsize=14,fontweight="bold",pad=13)
cb=fig2.colorbar(im,ax=ax2,shrink=.83,pad=.04,ticks=[1,2,3,4,5])
cb.outline.set_visible(False)
fig2.tight_layout()
save(fig2,"04_cluster_profiles")

# Figure 3. Persona proportions within each cluster.
fig3,ax=plt.subplots(figsize=(9,4.9))
left=np.zeros(best_k)
for code,color in zip(ORDER,pc_colors):
    vals=props[code].to_numpy()
    ax.barh(np.arange(best_k),vals,left=left,color=color,edgecolor="white",
            lw=.8,height=.6,label=code)
    for i,v in enumerate(vals):
        if v>=.10:
            ax.text(left[i]+v/2,i,f"{v:.0%}",va="center",ha="center",fontsize=9,
                    color="white" if code in ["HHH","HLH","LHH","LLH"] else "#243746")
    left+=vals
ax.invert_yaxis()
ax.set_xlim(0,1)
ax.xaxis.set_major_formatter(PercentFormatter(1))
ax.set_yticks(range(best_k),[f"{c} (n={int(profiles.loc[c,'n'])})" for c in cs])
ax.set_xlabel(tr("簇内Persona构成比例","Persona composition within cluster"))
ax.set_title(tr("探索性聚类与预设Persona的对应关系","Exploratory clusters and predefined Persona"),
             loc="left",fontsize=15,fontweight="bold",pad=16)
ax.legend(ncol=4,frameon=False,loc="upper center",bbox_to_anchor=(.5,-.17))
fig3.subplots_adjust(left=.18,right=.96,bottom=.25,top=.88)
save(fig3,"04_cluster_persona_comparison")
plt.show()
