"""Ordinal CFA: independent Python DWLS + approximate mean/variance adjustment.
Not a byte-for-byte implementation of lavaan WLSMV/lavTestLRT.
Run from analysis/03_internal_structure/ or the project root.
"""
from pathlib import Path
from itertools import combinations
import numpy as np
import pandas as pd
from scipy.stats import norm, multivariate_normal, chi2, ncx2
from scipy.optimize import minimize_scalar, least_squares, brentq

BASE = Path(__file__).resolve().parent
ROOT = BASE.parents[1]
OUTPUT = BASE / "output"
OUTPUT.mkdir(exist_ok=True)
ITEMS = [f"Q{i:02d}" for i in range(1, 25)]


def thresholds(x):
    """Empirical marginal thresholds and their influence functions."""
    categories, counts = np.unique(x, return_counts=True)
    code = np.searchsorted(categories, x)
    th = norm.ppf(np.cumsum(counts)[:-1] / len(x))
    influence = ((code[:, None] <= np.arange(len(th)))
                 - norm.cdf(th)) / norm.pdf(th)
    return code, th, influence


def score(a, b, rho):
    """Bivariate-normal cell probabilities and the rho score."""
    a, b = np.r_[-np.inf, a, np.inf], np.r_[-np.inf, b, np.inf]
    cdf = np.zeros((len(a), len(b)))
    cdf[-1, :], cdf[:, -1] = norm.cdf(b), norm.cdf(a)
    points = np.stack(
        np.meshgrid(a[1:-1], b[1:-1], indexing="ij"), axis=-1
    )
    mv = multivariate_normal(mean=[0, 0], cov=[[1, rho], [rho, 1]])
    cdf[1:-1, 1:-1] = mv.cdf(points)
    derivative = np.zeros(cdf.shape)
    # Plackett identity: derivative of bivariate normal CDF wrt rho.
    derivative[1:-1, 1:-1] = mv.pdf(points)
    probabilities = np.clip(np.diff(np.diff(cdf, axis=0), axis=1),
                            1e-14, 1)
    derivative = np.diff(np.diff(derivative, axis=0), axis=1)
    return derivative / probabilities, probabilities


def pair_estimate(x, y):
    """Two-step polychoric rho and respondent-level influence function."""
    i, a, ia = thresholds(x)
    j, b, ib = thresholds(y)
    tab = np.zeros((len(a) + 1, len(b) + 1))
    np.add.at(tab, (i, j), 1)

    fit = minimize_scalar(
        lambda r: -(tab * np.log(score(a, b, r)[1])).sum(),
        bounds=(-0.995, 0.995), method="bounded"
    )
    if not fit.success:
        raise RuntimeError("Polychoric fit failed")
    rho = fit.x

    def sc(a, b, r):
        return score(a, b, r)[0][i, j]

    h = 1e-4
    s = sc(a, b, rho)
    information = -(sc(a, b, rho + h) - sc(a, b, rho - h)).mean() / (2*h)
    if information <= 0:
        raise RuntimeError("Nonpositive observed information")

    # Account for estimation of marginal thresholds.
    jac = []
    for k in range(len(a) + len(b)):
        v = np.r_[a, b]
        v[k] += h
        s1 = sc(v[:len(a)], v[len(a):], rho)
        v[k] -= 2*h
        s0 = sc(v[:len(a)], v[len(a):], rho)
        jac.append((s1 - s0).mean() / (2*h))

    influence = (s + np.column_stack([ia, ib]) @ jac) / information
    return rho, influence


def main():
    X = pd.read_csv(ROOT / "data/processed/cleaned_responses.csv")[ITEMS]
    assert X.notna().all().all() and X.isin(range(1, 6)).all().all()
    X = X.to_numpy()
    n, p = X.shape
    pairs = list(combinations(range(p), 2))
    i, j = np.array(pairs).T
    m = len(pairs)

    # 1. Ordinal summary statistics: polychoric correlations and their
    #    asymptotic covariance estimated by empirical influence functions.
    observed, influence = [], []
    print("Estimating ordinal correlation weights...", flush=True)
    for q, r in pairs:
        rho, IF = pair_estimate(X[:, q], X[:, r])
        observed.append(rho)
        influence.append(IF)
    observed = np.array(observed)
    Gamma = np.cov(np.stack(influence), bias=True)
    if np.any(np.diag(Gamma) <= 0):
        raise RuntimeError("Nonpositive estimated sampling variance")
    sqrtW = 1 / np.sqrt(np.diag(Gamma))
    A = sqrtW[:, None] * Gamma * sqrtW
    threshold_count = sum(len(np.unique(X[:, k])) - 1 for k in range(p))
    print(f"N={n}; items={p}; ordinal thresholds={threshold_count}")
    previous = OUTPUT / "01_polychoric_matrix.csv"
    if previous.exists():
        old = pd.read_csv(previous, index_col=0).to_numpy()[i, j]
        print("Max difference from previous polychoric matrix:",
              np.max(np.abs(old - observed)))

    # 2. CFA: diagonal weighted least squares of ordinal correlations.
    #    Indicators and latent variables standardized; residual variances
    #    1 - loading^2. No cross-loadings or residual correlations.
    def fit_model(k, orthogonal):
        group = np.repeat(np.arange(3), 8) if k == 3 else np.zeros(p, int)
        free_correlations = 3 if k == 3 and not orthogonal else 0

        def predict(params):
            loadings = params[:p]
            Phi = np.eye(k)
            if free_correlations:
                r12, r13, partial = params[p:]
                # Partial-correlation parameterization guarantees Phi is PD.
                r23 = r12*r13 + partial*np.sqrt((1-r12*r12)*(1-r13*r13))
                Phi[0,1] = Phi[1,0] = r12
                Phi[0,2] = Phi[2,0] = r13
                Phi[1,2] = Phi[2,1] = r23
            predicted = loadings[i] * loadings[j] * Phi[group[i], group[j]]
            return predicted, Phi

        start = np.r_[np.repeat(0.7, p), np.zeros(free_correlations)]
        lower = np.r_[np.repeat(-0.999, p), np.repeat(-0.99, free_correlations)]
        upper = np.r_[np.repeat(0.999, p), np.repeat(0.99, free_correlations)]
        fit = least_squares(
            lambda theta: sqrtW * (observed - predict(theta)[0]),
            start, bounds=(lower, upper), max_nfev=3000
        )
        if not fit.success:
            raise RuntimeError("CFA model failed to converge")
        predicted, Phi = predict(fit.x)
        return fit, predicted, Phi

    # 3. Approximate mean/variance-corrected test.
    #    This empirical-influence implementation is not lavaan WLSMV.
    def adjust_test(raw_stat, projection, df):
        U = projection @ A
        t1, t2 = np.trace(U), np.trace(U @ U)
        scaling = np.sqrt(t2 / df)
        shift = df - t1 / scaling
        scaled = raw_stat / scaling + shift
        return scaled, scaling, shift

    def model_test(residual, jac):
        projection = np.eye(m) - jac @ np.linalg.pinv(jac)
        df = m - jac.shape[1]
        raw_stat = n * np.sum(residual ** 2)
        scaled, scaling, shift = adjust_test(raw_stat, projection, df)
        return raw_stat, scaled, df, projection, scaling, shift

    def rmsea_ci(stat, df):
        # Conventional noncentral-chi-square inversion of adjusted test.
        def ncp_at(target):
            if ncx2.cdf(stat, df, 0) <= target:
                return 0.0
            upper = 1.0
            while ncx2.cdf(stat, df, upper) > target:
                upper *= 2
            return brentq(lambda a: ncx2.cdf(stat, df, a)-target, 0, upper)
        return np.sqrt(np.array([ncp_at(.95), ncp_at(.05)]) / (df*(n-1)))

    baseline = model_test(sqrtW * observed, np.zeros((m, 0)))
    b_stat, b_df = baseline[1], baseline[2]
    rows, stored = [], {}

    for name, k, ortho in [
        ("one_factor", 1, True),
        ("three_orthogonal", 3, True),
        ("three_correlated", 3, False)
    ]:
        fit, predicted, Phi = fit_model(k, ortho)
        test = model_test(fit.fun, fit.jac)
        raw, stat, df, projection, scaling, shift = test

        cfi = 1 - max(stat-df, 0) / max(stat-df, b_stat-b_df, 0)
        tli = (b_stat/b_df-stat/df) / (b_stat/b_df-1)
        rmsea = np.sqrt(max((stat-df)/(df*(n-1)), 0))
        lo, hi = rmsea_ci(stat, df)
        # Correlation-based standardized residual RMS, retaining diagonal
        # zeros in the lower-triangular denominator (p*(p+1)/2).
        srmr = np.sqrt(np.sum((observed-predicted)**2)/(p*(p+1)/2))

        rows.append({
            "model": name, "DWLS_chi2": raw,
            "adjusted_chi2": stat, "df": df,
            "p": chi2.sf(stat, df), "CFI_approx": cfi,
            "TLI_approx": tli, "RMSEA_approx": rmsea,
            "RMSEA90_lower_approx": lo, "RMSEA90_upper_approx": hi,
            "SRMR_corr": srmr, "scaling": scaling, "shift": shift
        })
        stored[name] = (fit, Phi, test)
        print("Model completed:", name)

    result = pd.DataFrame(rows)
    print("\nCFA model comparison (approximate adjusted statistics):")
    print(result[["model", "adjusted_chi2", "df", "p",
                  "CFI_approx", "TLI_approx", "RMSEA_approx",
                  "SRMR_corr"]].to_string(index=False,
                      float_format=lambda x: f"{x:.3f}"))
    result.to_csv(OUTPUT / "06_cfa_model_comparison.csv",
                  index=False, encoding="utf-8-sig")

    # 4. Standardized loadings and factor correlations of the main model.
    fit, Phi, test = stored["three_correlated"]
    loadings = pd.DataFrame({
        "item": ITEMS, "factor": np.repeat(["D1","D2","D3"], 8),
        "loading": fit.x[:p], "uniqueness": 1-fit.x[:p]**2
    })
    cor = pd.DataFrame(Phi, index=["D1","D2","D3"],
                       columns=["D1","D2","D3"])
    print("\nStandardized loadings:")
    print(loadings.round(3).to_string(index=False))
    print("\nFactor correlations:")
    print(cor.round(3))
    loadings.to_csv(OUTPUT / "06_cfa_loadings.csv",
                    index=False, encoding="utf-8-sig")
    cor.to_csv(OUTPUT / "06_cfa_factor_correlations.csv")

    # 5. Approximate nested robust difference diagnostic.
    #    Local projection difference, not lavaan scaled-and-shifted LRT.
    t0 = stored["three_orthogonal"][2]
    t1 = stored["three_correlated"][2]
    delta_df = t0[2]-t1[2]
    delta_raw = t0[0]-t1[0]
    delta_stat, _, _ = adjust_test(
        delta_raw, t0[3]-t1[3], delta_df
    )
    delta_p = chi2.sf(delta_stat, delta_df)
    print(f"\nApproximate nested comparison: chi2={delta_stat:.3f}, "
          f"df={delta_df}, p={delta_p:.4f}")
    pd.DataFrame([{
        "approx_delta_chi2": delta_stat, "df": delta_df, "p": delta_p
    }]).to_csv(OUTPUT / "06_cfa_nested_approx.csv", index=False)

    print("\nNote: independent ordinal DWLS with empirical influence-function "
          "mean/variance adjustment; not exact lavaan WLSMV.")


if __name__ == "__main__":
    main()
