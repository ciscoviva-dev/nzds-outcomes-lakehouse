"""Build and execute 02_bayesian_disparity_modelling.ipynb against gold/outcomes_mart (Delta v2)."""

import asyncio
import sys
from pathlib import Path
import nbformat
from nbformat.v4 import new_code_cell, new_markdown_cell, new_notebook
from nbclient import NotebookClient
from nb_runner import ensure_current_python_kernel

if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
ensure_current_python_kernel()

NOTEBOOKS_DIR = Path(__file__).resolve().parent.parent
OUT_NB = NOTEBOOKS_DIR / "02_bayesian_disparity_modelling.ipynb"

cells = [
    new_markdown_cell(
        """# Bayesian Statistical Modelling: Regional Shrinkage, DiD Posteriors & RR3 Uncertainty

**Objective:** Apply Bayesian inference (`scipy` + `numpy` exact conjugate, Empirical-Bayes hierarchical partial pooling, and discrete measurement-error posteriors) to solve three real statistical challenges in the **NZ Disability Strategy (2026–2030)** Lakehouse (`gold/outcomes_mart` `v2`):

1. **Small-Area & Intersectional Noise (Hierarchical Beta-Binomial Partial Pooling):** When monitoring minoritised disabled cohorts across New Zealand's 16 Regional Councils (e.g., *Pacific disabled adults in employment*), small regions (`N = 33–60`) exhibit extreme sampling volatility (`35.7%` to `60.0%`). How much of that spread is real vs. small-denominator noise?
2. **Policy Direction-of-Change Posteriors (`2018 → 2023` Housing Quality):** Did the disability damp-housing gap narrow or widen between the 2018 and 2023 Censuses across each region, and what is the posterior probability $P(\\Delta_{2023} > \\Delta_{2018} \\mid \\text{data})$?
3. **Stats NZ Random Rounding to Base 3 (RR3) & 10-Year Wage Trajectory (`2017–2026`):** How does incorporating Stats NZ's exact discrete RR3 transition kernel widen small-cell credible intervals (e.g., regional NZSL speakers), and what is the posterior trend slope of the `15–64` hourly wage gap?"""
    ),
    new_markdown_cell("## 1. Setup, Lakehouse Connection & Missing/Suppressed Cell Screening"),
    new_code_cell(
        """import sys
from pathlib import Path
import numpy as np
import pandas as pd
from scipy import integrate, stats
from scipy.optimize import minimize
from scipy.special import betaln
import matplotlib.pyplot as plt
import seaborn as sns

%matplotlib inline
plt.rcParams["figure.dpi"] = 120
sns.set_theme(style="whitegrid", rc={"axes.edgecolor": "#d1d5db", "grid.color": "#eceae0"})
rng = np.random.default_rng(2026)

PIPELINE_DIR = (Path.cwd().parent / "pipeline") if (Path.cwd().parent / "pipeline").exists() else (Path.cwd() / "pipeline")
if str(PIPELINE_DIR) not in sys.path:
    sys.path.insert(0, str(PIPELINE_DIR))

from nzds_pipeline.config import PipelineConfig
from nzds_pipeline.lakehouse import Lakehouse

lake = Lakehouse(PipelineConfig.from_env())
df = lake.open("gold", "outcomes_mart").to_pandas()

# Audit missingness / suppression before modelling
ext_census = df.query("tier == 'extended' and source == 'Stats NZ - Census'")
print(f"gold/outcomes_mart (Delta v{lake.open('gold', 'outcomes_mart').version()}): {len(df):,} total rows")
print(f"Extended Census rows: {len(ext_census):,}")
print(f"  Populated (numerator & Total stated denominator >= 20): {ext_census['value'].notna().sum():,}")
print(f"  Suppressed ('S' confidentialised or denominator < 20) : {(ext_census['suppression'] == 'S').sum():,}")"""
    ),
    new_markdown_cell(
        """**Data Screening & Missing-Value Strategy:**
Out of `53,400` extended Census rows in `gold/outcomes_mart` (`v2`), `40,425` carry observed `numerator_count` and `"Total stated"` `denominator_count >= 20`, while `12,975` are marked `suppression == 'S'` (`NULL` values). As established in Notebook 01, suppressed cells represent confidentialised counts (`'c'`) or denominators below Stats NZ's RR3 reliability threshold (`< 20`), so we retain only non-suppressed count pairs `(y, n)` for likelihood evaluation rather than imputing synthetic counts."""
    ),
    new_markdown_cell(
        """## 2. Model 1: Hierarchical Beta-Binomial Partial Pooling Across 16 Regions

For region $r \\in \\{1, \\dots, 16\\}$ with observed employed count $y_r$ out of `"Total stated"` adults $n_r$:

$$\\theta_r \\sim \\text{Beta}(\\alpha_0, \\beta_0), \\qquad y_r \\mid \\theta_r \\sim \\text{Binomial}(n_r, \\theta_r)$$

Integrating out $\\theta_r$ yields the **Beta-Binomial marginal likelihood**, from which we estimate hyperparameters $(\\hat{\\alpha}_0, \\hat{\\beta}_0)$ via Empirical Bayes (Type-II Maximum Likelihood) separately for Disabled and Non-disabled Pacific adults (`15+`, 2023 Census). The regional posterior is then conjugate:

$$\\theta_r \\mid y_r, n_r \\sim \\text{Beta}(\\hat{\\alpha}_0 + y_r,\\; \\hat{\\beta}_0 + n_r - y_r)$$"""
    ),
    new_code_cell(
        """pac_emp = df[
    (df["indicator"] == "Percentage of adults employed (Census regional)")
    & (df["date"] == "2023")
    & (df["age"] == "15 years and over")
    & (df["ethnicity"] == "Pacific peoples")
    & (df["gender"] == "All")
    & (~df["geography"].str.contains("Health Region"))
    & (df["geography"] != "New Zealand")
    & df["value"].notna()
].copy()

piv_pac = pac_emp.pivot(
    index="geography",
    columns="disability_status",
    values=["numerator_count", "denominator_count", "value"]
).dropna()

def fit_empirical_bayes_beta_binomial(y: np.ndarray, n: np.ndarray) -> tuple[float, float]:
    def neg_log_marginal(log_ab: np.ndarray) -> float:
        a, b = np.exp(log_ab[0]), np.exp(log_ab[1])
        ll = betaln(a + y, b + n - y) - betaln(a, b)
        return -float(np.sum(ll))
    res = minimize(neg_log_marginal, x0=np.log([20.0, 20.0]), method="Nelder-Mead")
    return float(np.exp(res.x[0])), float(np.exp(res.x[1]))

def hdi_95(samples: np.ndarray) -> tuple[float, float]:
    s = np.sort(samples)
    m = int(np.floor(0.95 * len(s)))
    widths = s[m:] - s[:len(s) - m]
    i = int(np.argmin(widths))
    return float(s[i]), float(s[i + m])

y_d = piv_pac["numerator_count"]["Disabled"].values
n_d = piv_pac["denominator_count"]["Disabled"].values
y_n = piv_pac["numerator_count"]["Non-disabled"].values
n_n = piv_pac["denominator_count"]["Non-disabled"].values

a_d, b_d = fit_empirical_bayes_beta_binomial(y_d, n_d)
a_n, b_n = fit_empirical_bayes_beta_binomial(y_n, n_n)

print(f"Disabled hyperprior     : alpha0={a_d:.2f}, beta0={b_d:.2f} (prior mean={100*a_d/(a_d+b_d):.1f}%, pseudo-N={a_d+b_d:.1f})")
print(f"Non-disabled hyperprior : alpha0={a_n:.2f}, beta0={b_n:.2f} (prior mean={100*a_n/(a_n+b_n):.1f}%, pseudo-N={a_n+b_n:.1f})\\n")

# Draw 50,000 posterior samples per region to compute shrunk rates, 95% HDIs, and P(Gap < National)
nz_pac = df[
    (df["indicator"] == "Percentage of adults employed (Census regional)")
    & (df["date"] == "2023")
    & (df["age"] == "15 years and over")
    & (df["ethnicity"] == "Pacific peoples")
    & (df["gender"] == "All")
    & (df["geography"] == "New Zealand")
].set_index("disability_status")
nz_gap = float(nz_pac.loc["Disabled", "value"] - nz_pac.loc["Non-disabled", "value"])

rows_eb = []
for idx, geo in enumerate(piv_pac.index):
    samp_d = 100.0 * rng.beta(a_d + y_d[idx], b_d + n_d[idx] - y_d[idx], size=50_000)
    samp_n = 100.0 * rng.beta(a_n + y_n[idx], b_n + n_n[idx] - y_n[idx], size=50_000)
    gap_samp = samp_d - samp_n
    lo_d, hi_d = hdi_95(samp_d)
    lo_g, hi_g = hdi_95(gap_samp)
    raw_d_rate = 100.0 * y_d[idx] / n_d[idx]
    rows_eb.append({
        "geography": geo,
        "n_disabled": int(n_d[idx]),
        "raw_dis_pct": round(raw_d_rate, 1),
        "post_dis_pct": round(float(samp_d.mean()), 1),
        "shrink_shift_pp": round(float(samp_d.mean() - raw_d_rate), 1),
        "dis_hdi_low": round(lo_d, 1),
        "dis_hdi_high": round(hi_d, 1),
        "post_gap_pp": round(float(gap_samp.mean()), 1),
        "gap_hdi_low": round(lo_g, 1),
        "gap_hdi_high": round(hi_g, 1),
        "p_worse_than_nz": round(float((gap_samp < nz_gap).mean()), 3),
    })

eb_df = pd.DataFrame(rows_eb).sort_values("n_disabled")
print(f"National Pacific adult employment gap: {nz_gap:.1f} pp")
print(eb_df[["geography", "n_disabled", "raw_dis_pct", "post_dis_pct", "shrink_shift_pp", "post_gap_pp", "p_worse_than_nz"]].to_string(index=False))"""
    ),
    new_markdown_cell(
        """**Empirical-Bayes Partial Pooling Findings & Caveat:**
* **Strong noise regularisation in small South Island regions:** In **Nelson ($n = 60$)** and **Marlborough ($n = 57$)**, unpooled raw disabled Pacific employment rates spike to `60.0%` and `57.9%`. Because the cross-regional hyperprior has pseudo-sample concentration $\\alpha_0 + \\beta_0 = 124.1$ centered at `42.9%`, partial pooling shrinks those noisy extremes by **`−11.5 pp` (`→ 48.5%`)** and **`−10.3 pp` (`→ 47.6%`)**. Conversely, **Tasman ($n = 42$, raw `35.7%`)** and **West Coast ($n = 33$, raw `36.4%`)** are pulled upward by **`+5.4 pp` and `+5.1 pp`** toward `41.1%–41.5%`.
* **Large-sample precision in metropolitan centres:** **Wellington ($n = 2,856$, gap `−29.0 pp`, `P = 0.972`)** and **Auckland ($n = 14,115$, rate `34.0% → 34.1%`, gap `−27.6 pp`, `P = 0.842`)** sit worse than the national Pacific `15+` benchmark (`−27.2 pp`). *(Methodological note: Empirical Bayes plugs in point estimates $(\\hat{\\alpha}_0, \\hat{\\beta}_0)$ from $R = 16$ regions rather than integrating over a hyperprior distribution, so 95% HDIs are slightly narrower than a full MCMC hierarchy.)*"""
    ),
    new_code_cell(
        """fig, axes = plt.subplots(1, 2, figsize=(14.2, 6.0))

# Left: Shrinkage plot (Raw MLE vs Hierarchical Posterior Mean)
eb_plot = eb_df.sort_values("raw_dis_pct").reset_index(drop=True)
y_idx = np.arange(len(eb_plot))
axes[0].axvline(100 * a_d / (a_d + b_d), color="#493276", linestyle="--", linewidth=1.4, label=f"Hyperprior mean ({100*a_d/(a_d+b_d):.1f}%)")
for i, r in eb_plot.iterrows():
    axes[0].plot([r["raw_dis_pct"], r["post_dis_pct"]], [i, i], color="#9ca3af", linewidth=1.8, zorder=2)
axes[0].scatter(eb_plot["raw_dis_pct"], y_idx, color="#d97706", s=55, label="Unpooled Raw Rate (%)", zorder=3)
axes[0].scatter(eb_plot["post_dis_pct"], y_idx, color="#1f5f6b", s=60, label="Hierarchical Posterior Mean (%)", zorder=4)
axes[0].set_yticks(y_idx)
axes[0].set_yticklabels([f"{r['geography']} (n={r['n_disabled']:,})" for _, r in eb_plot.iterrows()], fontsize=8.8)
axes[0].set_xlabel("Disabled Pacific Adult Employment Rate (%)")
axes[0].set_title("Bayesian Shrinkage: Raw vs Partially Pooled Rates", fontsize=11, fontweight="bold", color="#2c1e47")
axes[0].legend(loc="upper center", bbox_to_anchor=(0.5, -0.11), ncol=2, fontsize=8.3, frameon=True)

# Right: Forest plot of Posterior Employment Gap (95% HDI) vs National Benchmark
eb_gap = eb_df.sort_values("post_gap_pp").reset_index(drop=True)
yg = np.arange(len(eb_gap))
axes[1].axvline(nz_gap, color="#9d2020", linestyle="--", linewidth=1.4, label=f"NZ Pacific Gap ({nz_gap:.1f} pp)")
axes[1].hlines(y=yg, xmin=eb_gap["gap_hdi_low"], xmax=eb_gap["gap_hdi_high"], color="#568c9a", linewidth=2.4, label="95% Credible Interval (HDI)")
axes[1].scatter(eb_gap["post_gap_pp"], yg, color="#1f5f6b", s=55, zorder=3, label="Posterior Gap Mean")
axes[1].set_yticks(yg)
axes[1].set_yticklabels(eb_gap["geography"], fontsize=8.8)
axes[1].set_xlabel("Employment Gap: Disabled − Non-disabled (pp)")
axes[1].set_title("Posterior Regional Employment Gaps & 95% HDIs", fontsize=11, fontweight="bold", color="#2c1e47")
axes[1].legend(loc="upper center", bbox_to_anchor=(0.5, -0.11), ncol=2, fontsize=8.3, frameon=True)

plt.tight_layout()
plt.show()"""
    ),
    new_markdown_cell(
        """**Visual Insight — Shrinkage Mechanics & Decision Uncertainty:**
On the left, small-sample regions (`n = 33–60`) exhibit long horizontal shrinkage arrows pulling extreme outliers inward toward the `42.9%` hyperprior mean, whereas high-denominator regions (`Auckland n=14,115`, `Wellington n=2,856`, `Waikato n=1,173`) barely move. On the right, the 95% HDI forest plot prevents false league-table rankings: most regional Pacific employment gaps overlap the `−27.2 pp` national benchmark once uncertainty is propagated, with **Wellington (`−29.0 pp`)** and **Auckland (`−27.6 pp`)** standing out with tighter intervals."""
    ),
    new_markdown_cell(
        """## 3. Model 2: Posterior Difference-in-Disparities (`2018 → 2023` Damp Housing)

Did housing-quality disparities between disabled and non-disabled New Zealanders improve between the 2018 and 2023 Censuses? For each region $r$ and Census wave $t \\in \\{2018, 2023\\}$, we sample from independent Beta posteriors $\\theta_{r,t,d} \\sim \\text{Beta}(1 + y_{r,t,d},\\; 1 + n_{r,t,d} - y_{r,t,d})$, form the disparity $\\Delta_{r,t} = 100(\\theta_{r,t,\\text{Dis}} - \\theta_{r,t,\\text{Non}})$, and evaluate the **difference-in-disparities posterior**:

$$\\delta_r = \\Delta_{r,2023} - \\Delta_{r,2018}$$

Since dwelling dampness is an adverse outcome, $\\delta_r > 0$ means the disability housing gap **worsened** between 2018 and 2023."""
    ),
    new_code_cell(
        """damp = df[
    (df["indicator"] == "Percentage of people living in damp dwellings (Census regional)")
    & (df["age"] == "All ages")
    & (df["ethnicity"] == "All")
    & (df["gender"] == "All")
    & (~df["geography"].str.contains("Health Region"))
    & df["value"].notna()
].copy()

dp = damp.pivot_table(
    index=["geography", "date"],
    columns="disability_status",
    values=["numerator_count", "denominator_count"]
).dropna()

did_rows = []
for geo in sorted(damp["geography"].unique()):
    if (geo, "2018") not in dp.index or (geo, "2023") not in dp.index:
        continue
    r18, r23 = dp.loc[(geo, "2018")], dp.loc[(geo, "2023")]
    g18 = 100.0 * (
        rng.beta(1 + r18["numerator_count", "Disabled"], 1 + r18["denominator_count", "Disabled"] - r18["numerator_count", "Disabled"], 50_000)
        - rng.beta(1 + r18["numerator_count", "Non-disabled"], 1 + r18["denominator_count", "Non-disabled"] - r18["numerator_count", "Non-disabled"], 50_000)
    )
    g23 = 100.0 * (
        rng.beta(1 + r23["numerator_count", "Disabled"], 1 + r23["denominator_count", "Disabled"] - r23["numerator_count", "Disabled"], 50_000)
        - rng.beta(1 + r23["numerator_count", "Non-disabled"], 1 + r23["denominator_count", "Non-disabled"] - r23["numerator_count", "Non-disabled"], 50_000)
    )
    delta = g23 - g18
    lo, hi = hdi_95(delta)
    did_rows.append({
        "geography": geo,
        "gap_2018_pp": round(float(g18.mean()), 2),
        "gap_2023_pp": round(float(g23.mean()), 2),
        "change_pp": round(float(delta.mean()), 2),
        "hdi_low": round(lo, 2),
        "hdi_high": round(hi, 2),
        "p_worsened": round(float((delta > 0).mean()), 4),
    })

did_df = pd.DataFrame(did_rows).sort_values("change_pp", ascending=False)
reg_only = did_df.query("geography != 'New Zealand'")
n_95 = int((reg_only["p_worsened"] >= 0.95).sum())
print(did_df.to_string(index=False))
print(f"\\nRegional Councils with P(gap worsened) >= 0.95: {n_95} of {len(reg_only)}")"""
    ),
    new_markdown_cell(
        """**Critical Policy Finding — Universal Widening of the Damp-Housing Gap (`2018 → 2023`):**
* **Nationally (`New Zealand`):** The damp-dwelling disparity between disabled and non-disabled people **widened from `+6.17 pp` in 2018 to `+8.03 pp` in 2023**—an increase of **`+1.86 pp` (95% superpopulation HDI `[+1.59, +2.13]`, $P(\\text{worsened}) = 1.0000$)**. While aggregate dwelling dampness declined after Healthy Homes standards were introduced, improvements accrued faster to non-disabled households than disabled households.
* **Across all 16 Regional Councils:** Every region exhibits a positive point estimate (`+0.41 pp` in Canterbury up to **`+3.96 pp` on the West Coast**, **`+2.61 pp` in Otago**, **`+2.59 pp` in Taranaki**, and **`+2.50 pp` in Northland**), with **10 of 16 regions exceeding 95% posterior probability that the disability gap widened** (Marlborough sits just below at `P = 0.9458`).
* **Methodological caveats:** (1) Because the Census is a full enumeration rather than a probability sample, these `Beta(1+y, 1+n-y)` intervals are **superpopulation model-based credible intervals** quantifying latent-propensity uncertainty, not finite-population sampling CIs. (2) Independent-wave Beta draws do not model longitudinal population overlap (~80% of residents appear in both Censuses) or the 2018 vs. 2023 Census response-rate / administrative-data imputation asymmetry (dwelling dampness cannot be imputed from admin records)."""
    ),
    new_code_cell(
        """did_plot = did_df.sort_values("change_pp", ascending=True).reset_index(drop=True)
yd = np.arange(len(did_plot))
colors_did = ["#9d2020" if g == "New Zealand" else ("#1f5f6b" if p >= 0.95 else "#6b7280") for g, p in zip(did_plot["geography"], did_plot["p_worsened"])]

fig, ax = plt.subplots(figsize=(10.5, 6.2))
ax.axvline(0, color="#374151", linestyle="--", linewidth=1.2, label="No change (2018 → 2023)")
for i, r in did_plot.iterrows():
    ax.plot([r["hdi_low"], r["hdi_high"]], [i, i], color=colors_did[i], linewidth=2.3)
ax.scatter(did_plot["change_pp"], yd, color=colors_did, s=60, zorder=3)
ax.set_yticks(yd)
ax.set_yticklabels([f"{r['geography']} (P={r['p_worsened']:.2f})" for _, r in did_plot.iterrows()], fontsize=9)
ax.set_xlabel("Change in Damp-Dwelling Gap 2018 → 2023 (pp; >0 = Disparity Widened)")
ax.set_title("Posterior Change in Regional Damp-Housing Disparity (95% HDI & P(Worsened))", fontsize=11.2, fontweight="bold", color="#2c1e47")
plt.tight_layout()
plt.show()"""
    ),
    new_markdown_cell(
        """**Visual Insight — Separating High-Certainty Widening from Small-Region Noise:**
The posterior forest plot distinguishes the **10 regions** where disparity growth clears `P ≥ 0.95` (**West Coast, Otago, Taranaki, Northland, Wellington, Auckland, Southland, Bay of Plenty, Waikato, Manawatū-Whanganui**) from the **6 regions** whose 95% HDIs still cross zero (**Marlborough `P=0.95`**, **Hawke's Bay `P=0.93`**, **Nelson `P=0.90`**, **Tasman `P=0.89`**, **Canterbury `P=0.88`**, **Gisborne `P=0.68`**)."""
    ),
    new_markdown_cell(
        """## 4. Model 3: RR3 Measurement-Error Likelihood & Bayesian Wage-Gap Trend (`2017–2026`)

1. **Stats NZ Random Rounding to Base 3 (RR3) Posterior:** Published Census counts $y_{\\text{obs}} \\in \\{0, 3, 6, \\dots\\}$ are generated from true latent integer counts $y_{\\text{true}}$ via Stats NZ's exact probability-conserving transition probabilities:
   * If $|y_{\\text{obs}} - y_{\\text{true}}| = 0$ ($y_{\\text{true}} \\equiv 0 \\pmod 3$): $P = 1$
   * If $|y_{\\text{obs}} - y_{\\text{true}}| = 1$: $P = 2/3$ (rounds to nearest multiple of 3)
   * If $|y_{\\text{obs}} - y_{\\text{true}}| = 2$: $P = 1/3$ (rounds to further multiple of 3; $2/3 + 1/3 = 1$)
   Marginalising over $y_{\\text{true}} \\in \\{\\max(0, y_{\\text{obs}}-2), \\dots, y_{\\text{obs}}+2\\}$ yields an **RR3-aware posterior** for small regional counts (demonstrated on *Disabled NZ Sign Language speakers* in small regions, plus a synthetic ultra-small count check at $y_{\\text{obs}} = 6$).
2. **Conjugate Bayesian Linear Regression (`2017–2026` HLFS Hourly Wage Gap — Nominal vs. Relative `%`):** Using a Jeffreys/non-informative Normal-Inverse-Gamma prior $p(\\beta, \\sigma^2) \\propto 1/\\sigma^2$, the marginal posterior of the annual slope $\\beta_1$ follows an exact **Student-$t$ distribution** with $\\nu = T - 2 = 8$ degrees of freedom. Crucially, we evaluate **both** the un-deflated nominal dollar gap (`$/hr`, which is mechanically stretched by ~30%+ cumulative CPI inflation over 2017–2026) and the **inflation-free relative percentage gap (`%`)**."""
    ),
    new_code_cell(
        """# Part A: Exact RR3-aware posterior vs Naive Beta posterior on small regional NZSL counts (2023)
nzsl_sub = df[
    (df["indicator"] == "Percentage of people who speak New Zealand Sign Language (Census regional)")
    & (df["date"] == "2023")
    & (df["age"] == "All ages")
    & (df["ethnicity"] == "All")
    & (df["gender"] == "All")
    & (df["disability_status"] == "Disabled")
    & (~df["geography"].str.contains("Health Region"))
    & df["value"].notna()
].sort_values("numerator_count").head(5)

def rr3_transition_prob(y_obs: int, y_true: int) -> float:
    d = abs(y_obs - y_true)
    if d == 0 and y_true % 3 == 0:
        return 1.0
    if d == 1 and y_obs % 3 == 0:
        return 2.0 / 3.0
    if d == 2 and y_obs % 3 == 0:
        return 1.0 / 3.0
    return 0.0

def compare_rr3_width(label: str, y_obs: int, n_obs: int) -> dict:
    theta_grid = np.linspace(0.00005, 0.04, 6000)
    naive_lo, naive_hi = 100 * stats.beta.ppf([0.025, 0.975], 1 + y_obs, 1 + n_obs - y_obs)
    like = np.zeros_like(theta_grid)
    for y_t in range(max(0, y_obs - 2), y_obs + 3):
        w = rr3_transition_prob(y_obs, y_t)
        if w > 0:
            like += w * stats.binom.pmf(y_t, n_obs, theta_grid)
    post_pdf = like / integrate.trapezoid(like, theta_grid)
    cdf = np.cumsum(post_pdf) * (theta_grid[1] - theta_grid[0])
    rr3_lo = 100 * float(theta_grid[np.searchsorted(cdf, 0.025)])
    rr3_hi = 100 * float(theta_grid[np.searchsorted(cdf, 0.975)])
    return {
        "geography": label,
        "y_obs_rr3": y_obs,
        "n_obs": n_obs,
        "naive_95_width_pp": round(float(naive_hi - naive_lo), 3),
        "rr3_95_width_pp": round(float(rr3_hi - rr3_lo), 3),
        "width_inflation_pct": round(float(((rr3_hi - rr3_lo) / (naive_hi - naive_lo) - 1) * 100), 1),
    }

rr3_rows = [compare_rr3_width(r.geography, int(round(r.numerator_count)), int(round(r.denominator_count))) for r in nzsl_sub.itertuples()]
rr3_rows.append(compare_rr3_width("Benchmark small cell (y=6)", 6, 2628))

print("RR3-Aware vs Naive 95% Credible Interval Width (2023 Disabled NZSL Speakers + y=6 benchmark):")
print(pd.DataFrame(rr3_rows).to_string(index=False))

# Part B: Conjugate Student-t Bayesian Linear Regression on 2017-2026 HLFS Hourly Wage Gap (15-64)
hlfs_hr = (
    df.query(
        "indicator == 'Median hourly earnings from wages and salaries (HLFS annual)' "
        "and age == '15-64 years'"
    )
    .pivot(index="date", columns="disability_status", values="value")
    .sort_index()
)
years = hlfs_hr.index.astype(float).values
t_centered = years - years.mean()
y_gap = (hlfs_hr["Disabled"] - hlfs_hr["Non-disabled"]).values  # negative $/hr (nominal)
y_pct = ((hlfs_hr["Disabled"] / hlfs_hr["Non-disabled"] - 1.0) * 100.0).values  # inflation-free % gap

def fit_student_t_trend(y_vec: np.ndarray) -> tuple[np.ndarray, np.ndarray, float, int, stats.rv_continuous, np.ndarray, float]:
    X_mat = np.column_stack([np.ones_like(t_centered), t_centered])
    b_hat, *_ = np.linalg.lstsq(X_mat, y_vec, rcond=None)
    res_v = y_vec - X_mat @ b_hat
    nu = len(y_vec) - 2
    s2_v = float((res_v @ res_v) / nu)
    cov_b = s2_v * np.linalg.inv(X_mat.T @ X_mat)
    se_s = float(np.sqrt(cov_b[1, 1]))
    dist = stats.t(df=nu, loc=b_hat[1], scale=se_s)
    return b_hat, cov_b, se_s, nu, dist, dist.ppf([0.025, 0.975]), float(dist.cdf(0.0))

beta_hat, cov_beta, se_slope, dof, slope_dist, ci_slope, p_widening = fit_student_t_trend(y_gap)
beta_pct, cov_pct, se_pct, _, pct_dist, ci_pct, p_widening_pct = fit_student_t_trend(y_pct)

print(f"\\nBayesian Wage-Gap Trend (2017–2026, 15-64 years):")
print(f"  [Nominal $/hr — inflation-confounded] intercept={beta_hat[0]:.2f}, slope=${beta_hat[1]:+.3f}/hr/yr (95% CrI [${ci_slope[0]:+.3f}, ${ci_slope[1]:+.3f}]), P(widening)={p_widening:.3f}")
print(f"  [Relative %   — inflation-free]       intercept={beta_pct[0]:.2f}%, slope={beta_pct[1]:+.3f} pp/yr (95% CrI [{ci_pct[0]:+.3f}, {ci_pct[1]:+.3f}]), P(widening)={p_widening_pct:.3f}, P(narrowing)={1-p_widening_pct:.3f}")"""
    ),
    new_markdown_cell(
        """**RR3 Uncertainty & Wage-Trend Findings (Nominal vs. Inflation-Free Relative `%`):**
* **RR3 Credible-Interval Inflation (Exact `1/3` Stats NZ Kernel):** On the smallest regional disabled NZSL counts (`West Coast y=24`, `Marlborough y=33`, `Gisborne y=36`, `Tasman y=42`, `Nelson y=60`), explicitly marginalising over Stats NZ's probability-conserving RR3 rounding kernel (`{1/3, 2/3, 1, 2/3, 1/3}`) widens the 95% credible interval by **`+1.2%` to `+2.6%`** relative to a naive binomial likelihood—and at our ultra-small `y = 6` benchmark cell (`n = 2,628`), interval inflation rises to **`+8.9%`**.
* **10-Year Wage-Gap Posterior Slope (`2017–2026`) — Avoiding Money Illusion:**
  * On **un-deflated nominal dollars**, the `15–64` hourly gap has a posterior slope of `−$0.098/hr/yr` (`95% CrI [−$0.321, +$0.124]`, `P(slope < 0) = 0.831`), but this is **mechanically confounded by `+46.7%` nominal wage inflation** (`$24.51 → $35.96/hr`) over the decade.
  * On the **inflation-free relative percentage scale**, the gap moved from `−12.3%` (`2017`) to `−7.4%` (`2026`), with a posterior slope of **`+0.076 pp/yr` (`95% CrI [−0.686, +0.838]`)** and **`P(widening) = 0.412` (`P(narrowing) = 0.588`)**—showing **no evidence of structural relative widening** once general wage inflation is removed *(and note that OLS residuals treat annual HLFS rotating-panel waves as i.i.d.)*."""
    ),
    new_code_cell(
        """fig, axes = plt.subplots(1, 2, figsize=(13.8, 4.8))

# Left: Posterior predictive band for 2017-2026 HLFS Hourly Wage Gap ($/hr)
t_grid = np.linspace(years.min(), years.max(), 200)
tc_grid = t_grid - years.mean()
X_grid = np.column_stack([np.ones_like(tc_grid), tc_grid])
mean_line = X_grid @ beta_hat
se_line = np.sqrt(np.sum((X_grid @ cov_beta) * X_grid, axis=1))
t_crit = stats.t.ppf(0.975, df=dof)

axes[0].axhline(0, color="#6b7280", linestyle=":", linewidth=1)
axes[0].fill_between(t_grid, mean_line - t_crit * se_line, mean_line + t_crit * se_line, color="#493276", alpha=0.18, label="95% Credible Band (Mean Trend)")
axes[0].plot(t_grid, mean_line, color="#493276", linewidth=2.2, label=f"Posterior Trend ({beta_hat[1]:+.2f} $/yr)")
axes[0].scatter(years, y_gap, color="#1f5f6b", s=60, zorder=4, label="Observed HLFS Gap ($/hr)")
axes[0].set_title("Bayesian Linear Trend: 15–64 Hourly Wage Gap (2017–2026)", fontsize=11, fontweight="bold", color="#2c1e47")
axes[0].set_xlabel("June Quarter Year")
axes[0].set_ylabel("Hourly Gap: Disabled − Non-disabled ($ NZD)")
axes[0].set_xticks(years.astype(int))
axes[0].legend(loc="lower left", fontsize=8.5, frameon=True)

# Right: Student-t posterior density of the INFLATION-FREE relative % annual slope
s_grid = np.linspace(beta_pct[1] - 4 * se_pct, beta_pct[1] + 4 * se_pct, 400)
pdf = pct_dist.pdf(s_grid)
axes[1].plot(s_grid, pdf, color="#1f5f6b", linewidth=2.4)
axes[1].fill_between(s_grid[s_grid < 0], 0, pdf[s_grid < 0], color="#9d2020", alpha=0.22, label=f"P(Relative widening < 0) = {p_widening_pct:.1%}")
axes[1].fill_between(s_grid[s_grid >= 0], 0, pdf[s_grid >= 0], color="#047857", alpha=0.22, label=f"P(Relative narrowing ≥ 0) = {1-p_widening_pct:.1%}")
axes[1].axvline(0, color="#374151", linestyle="--", linewidth=1.2)
axes[1].set_title("Inflation-Free Relative % Wage-Gap Slope Posterior (pp/yr)", fontsize=10.8, fontweight="bold", color="#2c1e47")
axes[1].set_xlabel("Annual Change in Relative Hourly Gap (% points / year)")
axes[1].set_ylabel("Posterior Density")
axes[1].legend(loc="upper left", fontsize=8.3, frameon=True)

plt.tight_layout()
plt.show()"""
    ),
    new_markdown_cell(
        """**Visual Insight — Separating Nominal Inflation from Real Relative Change:**
Comparing the nominal `$/hr` trajectory (left, stretched by `+46.7%` economy-wide wage inflation from 2017 to 2026) against the inflation-free relative `%` slope posterior (right, `+0.076 pp/yr`, `P(widening) = 41.2%`, `P(narrowing) = 58.8%`) prevents money illusion: disabled workers suffered a sharp temporary pay squeeze during the 2022–2023 inflation shock (`−$4.49/hr`, `−15.1%`), but over the full decade the relative pay gap has not structurally widened."""
    ),
    new_markdown_cell(
        """### Q&A

* **How much regional variation in minoritised disability outcomes is small-sample noise vs. structural disparity?** Substantial small-area volatility is noise: in 2023 Pacific disabled adult employment (`15+`), Empirical-Bayes Beta-Binomial partial pooling (`pseudo-N = 124.1`, prior mean `42.9%`) shrinks extreme small-sample outliers in Nelson (`n=60`, `60.0% → 48.5%`, `−11.5 pp`) and Marlborough (`n=57`, `57.9% → 47.6%`, `−10.3 pp`), while confirming `97.2%` and `84.2%` posterior probabilities that Wellington (`n=2,856`, gap `−29.0 pp`) and Auckland (`n=14,115`, gap `−27.6 pp`) perform worse than the national Pacific benchmark (`−27.2 pp`).
* **Did housing-quality disparities improve between the 2018 and 2023 Censuses?** No—the damp-dwelling gap between disabled and non-disabled people **widened nationally by `+1.86 pp`** (`+6.17 pp` in 2018 to `+8.03 pp` in 2023, `95% HDI [+1.59, +2.13]`, `P(worsened) = 1.0000`), and widened with `≥95%` posterior probability in `10` of New Zealand's `16` Regional Councils.
* **What is the trajectory of the disabled hourly wage gap from 2017 to 2026?** On an **inflation-free relative percentage basis**, the `15–64` hourly wage gap moved from `−12.3%` (`2017`) to `−7.4%` (`2026`), with a posterior slope of `+0.076 pp/yr` (`95% CrI [−0.686, +0.838]`, `P(widening) = 0.412`), showing no structural relative widening. On un-deflated nominal dollars, the slope is `−$0.098/hr/yr` (`P = 0.831`), which is largely a nominal inflation artefact (`+46.7%` wage growth over the decade).

### Data Analysis Key Findings

* **Partial pooling stabilises regional league tables:** Small-denominator Pacific disabled employment slices (`n = 33–60`) shift by `5.1 pp` to `11.5 pp` under Beta-Binomial shrinkage, whereas major urban regions (`Auckland`, `Wellington`, `Waikato`) shift by `≤0.1 pp`.
* **Damp-housing disparity widened across regions:** West Coast (`+3.96 pp`, `P=0.997`), Otago (`+2.61 pp`, `P=1.000`), Taranaki (`+2.59 pp`, `P=0.999`), Northland (`+2.50 pp`, `P=1.000`), Wellington (`+2.22 pp`, `P=1.000`), and Auckland (`+2.18 pp`, `P=1.000`) experienced the steepest growth in the disability damp-housing gap between 2018 and 2023.
* **RR3 measurement-error awareness:** Incorporating Stats NZ's exact probability-conserving base-3 random rounding kernel (`{1/3, 2/3, 1, 2/3, 1/3}`) widens 95% credible intervals by `+1.2%–+2.6%` at moderate regional NZSL counts (`y = 24–60`) and by `+8.9%` at `y = 6`, preventing overconfident precision claims on rounded Census counts.

### Insights or Next Steps

* **Surface shrunk credible intervals on small regional × ethnic slices:** Before publishing sub-regional or minoritised league tables in ministerial briefings, report partially pooled estimates alongside `P(worse than NZ)` (and extend to full MCMC hyperpriors when sub-regional territorial authorities are added).
* **Link tenure & landlord composition (`03_strategy_deep_dives.ipynb`):** Examine how `2018 → 2023` shifts between Kāinga Ora social housing and private landlords co-moved with the `+1.86 pp` widening in disabled damp-housing exposure."""
    ),
]

nb = new_notebook(
    cells=cells,
    metadata={
        "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
        "language_info": {"name": "python", "version": "3.12"},
    },
)

client = NotebookClient(nb, timeout=180, kernel_name="python3", resources={"metadata": {"path": str(NOTEBOOKS_DIR)}})
client.execute()
for c in nb.cells:
    if c.cell_type == "code":
        c["outputs"] = [o for o in c.get("outputs", []) if not (o.get("output_type") == "stream" and o.get("name") == "stderr" and ".ipython" in o.get("text", ""))]

with OUT_NB.open("w", encoding="utf-8") as f:
    nbformat.write(nb, f)

print(f"Successfully built and executed {OUT_NB} ({len(nb.cells)} cells)")
