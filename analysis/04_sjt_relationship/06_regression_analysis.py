from pathlib import Path
import numpy as np
import pandas as pd
from scipy.stats import chi2
from statsmodels.miscmodels.ordinal_model import OrderedModel

# 路径配置
ROOT = Path(__file__).resolve().parents[2]
DATA_PATH = ROOT / "data/processed/cleaned_responses.csv"
OUTPUT_DIR = Path(__file__).resolve().parent / "results"
OUTPUT_DIR.mkdir(exist_ok=True)

df = pd.read_csv(DATA_PATH)

# 自变量与因变量
X = df[["D1", "D2", "D3"]]
y = df["sjt_total"]

# 标准化自变量
X = (X - X.mean()) / X.std()

# 有序Logistic回归
model = OrderedModel(y, X, distr="logit")
fit = model.fit(method="bfgs", disp=False)

# 提取自变量的回归结果
variables = X.columns
ci = fit.conf_int().loc[variables]

results = pd.DataFrame({
    "变量": variables,
    "回归系数": fit.params.loc[variables].values,
    "标准误": fit.bse.loc[variables].values,
    "p值": fit.pvalues.loc[variables].values,
    "OR": np.exp(fit.params.loc[variables].values),
    "OR_CI下限": np.exp(ci.iloc[:, 0].values),
    "OR_CI上限": np.exp(ci.iloc[:, 1].values)
})

# 仅含阈值的空模型对数似然
counts = y.value_counts()
ll_null = (counts * np.log(counts / len(y))).sum()

# 似然比检验
lr = 2 * (fit.llf - ll_null)
lr_p = chi2.sf(lr, df=X.shape[1])

# 模型评价
model_summary = pd.DataFrame({
    "样本量": [len(y)],
    "Log_Likelihood": [fit.llf],
    "AIC": [fit.aic],
    "BIC": [fit.bic],
    "LR统计量": [lr],
    "自由度": [X.shape[1]],
    "LR_p值": [lr_p],
    "McFadden_R2": [1 - fit.llf / ll_null],
    "是否收敛": [fit.mle_retvals["converged"]]
})

# 导出结果
results.to_csv(
    OUTPUT_DIR / "ordinal_regression.csv",
    index=False,
    encoding="utf-8-sig"
)

model_summary.to_csv(
    OUTPUT_DIR / "regression_summary.csv",
    index=False,
    encoding="utf-8-sig"
)

print(results.round(4).to_string(index=False))
print(model_summary.round(4).to_string(index=False))