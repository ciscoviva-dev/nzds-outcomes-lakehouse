# Technical Validation & Stakeholder Report — Notebook 02: Bayesian Disparity Modelling

**Source Notebook:** [`02_bayesian_disparity_modelling.ipynb`](../02_bayesian_disparity_modelling.ipynb)  
**Data Lineage:** `gold/outcomes_mart` (Delta Lake, Stats NZ 2018 & 2023 Censuses `CEN23_HAD_058`, `CEN23_HAD_050`, `CEN23_HAD_033`; Stats NZ HLFS `INC_INC_016`)  
**Inference Stack:** Exact conjugate posteriors, Type-II Maximum Likelihood (Empirical Bayes) Beta-Binomial marginal likelihood optimisation, discrete RR3 convolution quadrature, and Normal–Inverse-Gamma / Student-$t$ linear regression (`scipy` + `numpy`, seed `2026`).

---

## Executive Summary

Official disability monitoring in Aotearoa New Zealand faces three structural statistical problems that standard frequentist point-estimate tables handle poorly:
1. **Small-area volatility in minoritised cohorts:** Disaggregating ethnic × disability outcomes across 16 Regional Councils produces denominators as small as $n = 33\text{–}60$, generating noisy league-table swings (`35.7%` to `60.0%`).
2. **Directional policy evaluation across Census waves:** Stakeholders need the direct probability that an equity gap *worsened* or *improved* between 2018 and 2023—not a binary "$p < 0.05$" test.
3. **Confidentiality perturbation (RR3) and short macroeconomic series:** Stats NZ perturbs every Census count via Random Rounding to Base 3 (RR3), and annual HLFS disability wage series span only $T = 10$ years (`2017–2026`).

Notebook 02 implements three purpose-built Bayesian models to resolve these issues, establishing that:
- **Empirical-Bayes partial pooling** shrinks noisy South Island Pacific disabled employment outliers by **`−11.5 pp` in Nelson** and **`−10.3 pp` in Marlborough**, while confirming high-precision urban gaps in **Wellington (`−29.0 pp`, $P = 0.972$ worse than NZ)** and **Auckland (`−27.6 pp`, $P = 0.842$)**.
- **The national damp-housing gap widened by `+1.86 pp`** (`+6.17 pp` in 2018 $\to$ `+8.03 pp` in 2023; `95% HDI [+1.59, +2.13]`, $P(\text{worsened}) = 1.0000$), with **10 of 16 regions** exceeding $95\%$ posterior probability of widening (Marlborough just misses at $P = 0.946$).
- **RR3 measurement-error marginalisation** (using Stats NZ's exact probability-conserving `{1/3, 2/3, 1, 2/3, 1/3}` kernel) widens 95% credible intervals by **`+1.2%` to `+2.6%`** on small regional NZSL counts ($y_{\text{obs}} = 24\text{–}60$, and **`+8.9%`** at $y = 6$).
- **Conjugate Student-$t$ trend regression (`2017–2026`)** separates nominal inflation from real pay parity: on an **inflation-free relative `%` basis**, the `15–64` hourly wage gap moved from `−12.3%` to `−7.4%` (`slope = +0.076 pp/yr`, `P(widening) = 0.412`), whereas un-deflated nominal dollars (`slope = −$0.098/hr/yr`, `P = 0.831`) are mechanically stretched by `+46.7%` economy-wide wage inflation.

---

## 1. Data Screening & Non-Imputation Rule

Before fitting likelihoods, extended Census rows in `gold/outcomes_mart` (`v2`: `61,033` total rows) are screened for confidentiality and small-cell reliability:
- **Populated count pairs $(y, n)$ with `"Total stated"` denominator $n \ge 20$:** `40,425` rows (out of `53,400` total extended Census rows).
- **Suppressed (`suppression == 'S'`) rows:** `12,975` extended Census rows (`value IS NULL`).

> **Governance Rule:** Suppressed cells represent Stats NZ primary confidentiality (`'c'`) or denominators $< 20$ where base-3 rounding error exceeds tolerable bounds. Likelihoods are evaluated strictly on observed $(y_r, n_r)$ pairs without synthetic imputation.

---

## 2. Model 1: Hierarchical Beta-Binomial Partial Pooling (Empirical Bayes)

### A. Mathematical Specification & Worked Validation

For region $r \in \{1, \dots, 16\}$ in cohort $d \in \{\text{Disabled}, \text{Non-disabled}\}$, let $y_{r,d}$ be the observed number of employed Pacific adults (`15+`, 2023 Census `CEN23_HAD_058`) out of `"Total stated"` Pacific adults $n_{r,d}$:

$$\theta_{r,d} \sim \text{Beta}(\alpha_{0,d}, \beta_{0,d}), \qquad y_{r,d} \mid \theta_{r,d} \sim \text{Binomial}(n_{r,d}, \theta_{r,d})$$

Integrating out the latent regional rates $\theta_{r,d}$ gives the **Beta-Binomial marginal log-likelihood** across all $R = 16$ regions (up to combinatorial constants independent of $\alpha_0, \beta_0$):

$$\ell(\alpha_{0,d}, \beta_{0,d}) = \sum_{r=1}^{16} \Big[\ln B(\alpha_{0,d} + y_{r,d},\; \beta_{0,d} + n_{r,d} - y_{r,d}) - \ln B(\alpha_{0,d}, \beta_{0,d})\Big]$$

Maximising $\ell(\alpha_{0,d}, \beta_{0,d})$ via Nelder–Mead (`Type-II MLE`) yields the Empirical-Bayes hyperparameters:
- **Disabled Pacific (`15+`):** $\hat{\alpha}_{0,\text{Dis}} = 53.20,\; \hat{\beta}_{0,\text{Dis}} = 70.92 \implies$ prior concentration $\nu_{0,\text{Dis}} = \hat{\alpha}_0 + \hat{\beta}_0 = \mathbf{124.12}$ ("pseudo-sample size") and prior mean $\mu_{0,\text{Dis}} = \frac{53.20}{124.12} = \mathbf{42.86\%}$ (`42.9%`).
- **Non-disabled Pacific (`15+`):** $\hat{\alpha}_{0,\text{Non}} = 115.51,\; \hat{\beta}_{0,\text{Non}} = 52.28 \implies \nu_{0,\text{Non}} = \mathbf{167.79}$ and $\mu_{0,\text{Non}} = \frac{115.51}{167.79} = \mathbf{68.84\%}$ (`68.8%`).

Conditional on $(\hat{\alpha}_{0,d}, \hat{\beta}_{0,d})$, each region's posterior is exact conjugate Beta:

$$\theta_{r,d} \mid y_{r,d}, n_{r,d} \sim \text{Beta}(\hat{\alpha}_{0,d} + y_{r,d},\; \hat{\beta}_{0,d} + n_{r,d} - y_{r,d})$$

Its posterior mean is an explicit **credibility-weighted convex combination** of the local raw rate $\hat{p}_{r,d} = y_{r,d}/n_{r,d}$ and the national hyperprior mean $\mu_{0,d}$:

$$\mathbb{E}[\theta_{r,d} \mid y_{r,d}, n_{r,d}] = \frac{\hat{\alpha}_{0,d} + y_{r,d}}{\nu_{0,d} + n_{r,d}} = w_{r,d}\,\hat{p}_{r,d} + (1 - w_{r,d})\,\mu_{0,d}, \qquad w_{r,d} = \frac{n_{r,d}}{n_{r,d} + \nu_{0,d}}$$

#### Step-by-Step Numerical Check (Validate by Hand)
1. **Nelson Region (Small Sample: $y = 36,\; n = 60$):**
   - Raw rate: $\hat{p}_{\text{Nelson}} = \frac{36}{60} = \mathbf{60.0\%}$.
   - Local credibility weight: $w_{\text{Nelson}} = \frac{60}{60 + 124.12} = \mathbf{0.3259}$ (`32.6%` local data, `67.4%` national prior).
   - Shrunk posterior mean: $\frac{53.20 + 36}{124.12 + 60} = \frac{89.20}{184.12} = 0.48447 \to \mathbf{48.5\%}$.
   - Shrinkage shift: $48.5\% - 60.0\% = \mathbf{-11.5\text{ pp}}$.
2. **Auckland Region (Large Sample: $y = 4{,}806,\; n = 14{,}115$):**
   - Raw rate: $\hat{p}_{\text{Auckland}} = \frac{4{,}806}{14{,}115} = 34.049\% \to \mathbf{34.0\%}$.
   - Local credibility weight: $w_{\text{Auckland}} = \frac{14{,}115}{14{,}115 + 124.12} = \mathbf{0.9913}$ (`99.1%` local data).
   - Shrunk posterior mean: $\frac{53.20 + 4{,}806}{124.12 + 14{,}115} = \frac{4{,}859.20}{14{,}239.12} = 0.34126 \to \mathbf{34.1\%}$ (`+0.1 pp` shift).
3. **National Benchmark Gap:** $8{,}154 / 22{,}101\;(36.9\%) - 128{,}874 / 201{,}057\;(64.1\%) = \mathbf{-27.2\text{ pp}}$.

---

### B. Technical Findings

| Region | Disabled $n_r$ | Raw Rate (%) | Posterior Mean (%) | Shrinkage Shift (pp) | Posterior Gap vs. Non-Disabled (pp) | $P(\text{Gap}_r < \text{NZ Gap } -27.2\text{ pp})$ |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| West Coast Region | 33 | 36.4 | 41.5 | +5.1 | −30.7 | 0.784 |
| Tasman Region | 42 | 35.7 | 41.1 | +5.4 | −30.8 | 0.804 |
| Marlborough Region | 57 | 57.9 | 47.6 | −10.3 | −24.4 | 0.237 |
| Nelson Region | 60 | 60.0 | 48.5 | −11.5 | −24.0 | 0.212 |
| Taranaki Region | 114 | 47.4 | 45.0 | −2.4 | −26.6 | 0.437 |
| Gisborne Region | 117 | 41.0 | 42.0 | +0.9 | −24.1 | 0.182 |
| Southland Region | 165 | 50.9 | 47.5 | −3.4 | −27.3 | 0.515 |
| Otago Region | 375 | 44.8 | 44.3 | −0.5 | −21.4 | 0.007 |
| Northland Region | 417 | 38.1 | 39.2 | +1.1 | −25.9 | 0.277 |
| Hawke's Bay Region | 444 | 47.3 | 46.3 | −1.0 | −22.6 | 0.019 |
| Manawatū-Whanganui Region | 546 | 42.3 | 42.4 | +0.1 | −24.5 | 0.093 |
| Bay of Plenty Region | 555 | 42.2 | 42.3 | +0.1 | −26.7 | 0.399 |
| Canterbury Region | 1,032 | 41.6 | 41.7 | +0.1 | −26.9 | 0.431 |
| Waikato Region | 1,173 | 42.7 | 42.7 | 0.0 | −22.9 | 0.002 |
| Wellington Region | 2,856 | 39.5 | 39.6 | +0.1 | −29.0 | **0.972** |
| Auckland Region | 14,115 | 34.0 | 34.1 | +0.1 | −27.6 | **0.842** |

![Bayesian Beta-Binomial Shrinkage and Regional Forest Plot](./figures/nb02_fig1_beta_binomial_shrinkage.png)

---

### C. Plain-English Explainer

Imagine ranking batting averages on opening week: a player with 3 hits in 5 at-bats (`60%`) is almost certainly not a true `.600` hitter, whereas a player with 500 at-bats is judged almost entirely on their own record. **Partial pooling** applies this exact logic to regional statistics. Because all 16 regions tell us that disabled Pacific adult employment typically clusters around `42.9%` (equivalent to `124` prior observations), a region with only `60` disabled Pacific adults (Nelson) gets pulled two-thirds of the way back toward the national pattern (`60.0% → 48.5%`), whereas Auckland (`14,115` adults) stands on its own data (`34.0% → 34.1%`).

### D. Stakeholder "So What?"

- **Avoid false regional league-table alarms:** Publishing unadjusted regional rankings would misleadingly crown Nelson (`60.0%`) a "best-practice outlier" and declare Tasman (`35.7%`) a crisis zone based on a handful of individuals.
- **Target Pacific employment commissioning where evidence is strong:** Over **76%** of disabled Pacific adults live in **Auckland (`14,115`) and Wellington (`2,856`)**, and both regions exhibit genuinely wider employment gaps (`−27.6 pp` and `−29.0 pp`) with high posterior certainty ($84.2\%$ and $97.2\%$). MSD and Pacific employment providers should concentrate targeted placement support in those two metropolitan labour markets.

---

## 3. Model 2: Posterior Difference-in-Disparities (`2018 → 2023` Damp Housing)

### A. Mathematical Specification & Worked Validation

For geography $r$, Census wave $t \in \{2018, 2023\}$, and disability status $d \in \{\text{Dis}, \text{Non}\}$ on `CEN23_HAD_050` (*people living in damp dwellings*, All ages), we place uniform $\text{Beta}(1, 1)$ priors on the underlying proportions:

$$\theta_{r,t,d} \mid y_{r,t,d}, n_{r,t,d} \sim \text{Beta}(1 + y_{r,t,d},\; 1 + n_{r,t,d} - y_{r,t,d})$$

We define the cross-sectional percentage-point disparity $\Delta_{r,t}$ and the longitudinal **Difference-in-Disparities (DiD)** parameter $\delta_r$:

$$\Delta_{r,t} = 100\big(\theta_{r,t,\text{Dis}} - \theta_{r,t,\text{Non}}\big), \qquad \delta_r = \Delta_{r,2023} - \Delta_{r,2018}$$

Because dwelling dampness is an adverse outcome, $\delta_r > 0$ means the equity gap **widened (worsened)**. Using $M = 50{,}000$ Monte Carlo draws $\delta_r^{(m)}$, we compute the 95% Highest Density Credible Interval (shortest interval containing $95\%$ mass) and exact directional probability $P(\delta_r > 0 \mid \text{data}) = \frac{1}{M}\sum_{m=1}^M \mathbb{I}(\delta_r^{(m)} > 0)$.

#### Step-by-Step Numerical Check — National (`New Zealand`)
Exact Census counts from `gold/outcomes_mart`:
- **2018 Disabled:** $y = 57{,}357,\; n = 198{,}048 \implies \mathbb{E}[\theta] = \frac{57{,}358}{198{,}050} = \mathbf{28.961\%}$
- **2018 Non-disabled:** $y = 736{,}506,\; n = 3{,}231{,}117 \implies \mathbb{E}[\theta] = \frac{736{,}507}{3{,}231{,}119} = \mathbf{22.794\%}$
- **2018 Disparity ($\Delta_{2018}$):** $28.961\% - 22.794\% = \mathbf{+6.17\text{ pp}}$
- **2023 Disabled:** $y = 69{,}477,\; n = 255{,}528 \implies \mathbb{E}[\theta] = \frac{69{,}478}{255{,}530} = \mathbf{27.190\%}$
- **2023 Non-disabled:** $y = 668{,}313,\; n = 3{,}487{,}857 \implies \mathbb{E}[\theta] = \frac{668{,}314}{3{,}487{,}859} = \mathbf{19.161\%}$
- **2023 Disparity ($\Delta_{2023}$):** $27.190\% - 19.161\% = \mathbf{+8.03\text{ pp}}$
- **Posterior Mean DiD ($\delta_{\text{NZ}}$):** $8.029 - 6.167 = \mathbf{+1.86\text{ pp}}$

**Analytic Posterior SD Verification:** Since Beta variances are $\frac{\alpha\beta}{(\alpha+\beta)^2(\alpha+\beta+1)} \approx \frac{p(1-p)}{n}$:

$$\text{SD}(\delta_{\text{NZ}}) = 100\sqrt{\frac{0.2896(0.7104)}{198{,}051} + \frac{0.2279(0.7721)}{3{,}231{,}120} + \frac{0.2719(0.7281)}{255{,}531} + \frac{0.1916(0.8084)}{3{,}487{,}860}} = 100\sqrt{1.911 \times 10^{-6}} = \mathbf{0.138\text{ pp}}$$

Thus the normal-approximated 95% HDI is $+1.86 \pm 1.96(0.138) = \mathbf{[+1.59,\; +2.13]\text{ pp}}$, matching our Monte Carlo HDI (`[+1.59, +2.13]`) identically, with $z = 13.5\sigma \implies P(\delta_{\text{NZ}} > 0) = \mathbf{1.0000}$.

---

### B. Technical Findings

| Geography | 2018 Gap (pp) | 2023 Gap (pp) | DiD Change $\delta_r$ (pp) | 95% HDI (pp) | $P(\text{Gap Worsened})$ |
| :--- | ---: | ---: | ---: | :---: | ---: |
| West Coast Region | +6.50 | +10.45 | **+3.96** | `[+1.14, +6.87]` | **0.9968** |
| Otago Region | +4.14 | +6.75 | **+2.61** | `[+1.46, +3.74]` | **1.0000** |
| Taranaki Region | +4.93 | +7.52 | **+2.59** | `[+0.99, +4.17]` | **0.9992** |
| Northland Region | +4.09 | +6.58 | **+2.50** | `[+1.16, +3.80]` | **0.9999** |
| Wellington Region | +6.60 | +8.82 | **+2.22** | `[+1.36, +3.05]` | **1.0000** |
| Auckland Region | +8.24 | +10.42 | **+2.18** | `[+1.65, +2.73]` | **1.0000** |
| Southland Region | +3.93 | +5.79 | **+1.87** | `[+0.22, +3.44]` | **0.9878** |
| **New Zealand (National)** | **+6.17** | **+8.03** | **+1.86** | **`[+1.59, +2.13]`** | **1.0000** |
| Marlborough Region | +2.12 | +3.84 | +1.71 | `[−0.32, +3.83]` | 0.9458 |
| Bay of Plenty Region | +4.96 | +6.47 | **+1.51** | `[+0.53, +2.50]` | **0.9986** |
| Nelson Region | +4.52 | +6.01 | +1.49 | `[−0.75, +3.80]` | 0.9015 |
| Waikato Region | +6.14 | +7.56 | **+1.42** | `[+0.61, +2.27]` | **0.9996** |
| Tasman Region | +3.14 | +4.45 | +1.30 | `[−0.77, +3.38]` | 0.8901 |
| Manawatū-Whanganui Region | +5.36 | +6.43 | **+1.07** | `[−0.03, +2.11]` | **0.9744** |
| Hawke's Bay Region | +5.38 | +6.36 | +0.98 | `[−0.31, +2.33]` | 0.9270 |
| Gisborne Region | +6.31 | +6.94 | +0.63 | `[−2.04, +3.29]` | 0.6787 |
| Canterbury Region | +6.22 | +6.63 | +0.41 | `[−0.27, +1.12]` | 0.8752 |

![Posterior Change in Regional Damp-Housing Disparity](./figures/nb02_fig2_damp_housing_did_forest.png)

---

### C. Plain-English Explainer

Overall housing dampness in New Zealand actually *fell* between 2018 and 2023 as Healthy Homes heating and insulation rules rolled out. However, **non-disabled households improved twice as fast (`−3.63 pp`, from `22.8%` down to `19.2%`) as disabled households (`−1.77 pp`, from `29.0%` down to `27.2%`)**. Consequently, the *relative disadvantage* faced by disabled people grew wider by `+1.86` percentage points—and we can state with virtually `100%` certainty nationally (and `>95%` certainty across 10 of 16 regions) that this widening is real rather than Census noise.

### D. Stakeholder "So What?"

- **Universal housing regulations alone do not close disability gaps:** Market-wide standards improved easier-to-upgrade dwellings first, leaving behind lower-income private rentals and uninsulated older dwellings disproportionately occupied by disabled people (investigated causally in Notebook 03).
- **Prioritise compliance enforcement and retrofit grants:** HUD, MBIE Tenancy Compliance, and EECA (*Warmer Kiwi Homes*) should pair Healthy Homes enforcement in **Auckland (`+10.42 pp` 2023 gap)** and **Wellington (`+8.82 pp`)** with targeted remediation in **West Coast (`+3.96 pp` widening)**, **Otago (`+2.61 pp`)**, and **Northland (`+2.50 pp`)**.

---

## 4. Model 3: Stats NZ RR3 Measurement-Error Kernel & Conjugate Student-$t$ Wage Trend

### A. Mathematical Specification & Worked Validation

#### Part 3A: Exact Discrete RR3 Convolution Likelihood
Stats NZ's Random Rounding to Base 3 (RR3) maps an unobserved true integer count $y_{\text{true}} \in \mathbb{N}_0$ to a published multiple of three $y_{\text{obs}} \in 3\mathbb{N}_0$ with probability-conserving transition kernel:

$$K(y_{\text{obs}} \mid y_{\text{true}}) = \begin{cases} 1, & |y_{\text{obs}} - y_{\text{true}}| = 0 \;\text{and}\; y_{\text{obs}} \equiv 0 \pmod 3 \\[4pt] \tfrac{2}{3}, & |y_{\text{obs}} - y_{\text{true}}| = 1 \;\text{and}\; y_{\text{obs}} \equiv 0 \pmod 3 \\[4pt] \tfrac{1}{3}, & |y_{\text{obs}} - y_{\text{true}}| = 2 \;\text{and}\; y_{\text{obs}} \equiv 0 \pmod 3 \\[4pt] 0, & \text{otherwise.} \end{cases}$$

> **Unbiasedness & Variance Check:** Suppose $y_{\text{true}} = 25 = 3(8) + 1$. Under Stats NZ RR3, $y_{\text{obs}} = 24$ ($d = 1$) with probability $\frac{2}{3}$ and $y_{\text{obs}} = 27$ ($d = 2$) with probability $\frac{1}{3}$ ($\frac{2}{3} + \frac{1}{3} = 1$, unbiased since $\frac{2}{3}(-1) + \frac{1}{3}(+2) = 0$). Conversely, given observed $y_{\text{obs}} = 24$, the five compatible latent integers $y_{\text{true}} \in \{22, 23, 24, 25, 26\}$ have exact likelihood weights $\{1/3, 2/3, 1, 2/3, 1/3\}$ (normalized posterior mixture weights $\{1/9, 2/9, 3/9, 2/9, 1/9\}$ with rounding variance $4/3$). Marginalising over $y_{\text{true}}$ yields the exact RR3-aware posterior density on $\theta \in (0, 1)$ under a $\text{Uniform}(0, 1)$ prior:
> $$p_{\text{RR3}}(\theta \mid y_{\text{obs}}, n_{\text{obs}}) \propto \sum_{y_t = \max(0, y_{\text{obs}}-2)}^{y_{\text{obs}}+2} K(y_{\text{obs}} \mid y_t) \binom{n_{\text{obs}}}{y_t} \theta^{y_t}(1 - \theta)^{n_{\text{obs}} - y_t}$$

#### Part 3B: Conjugate Normal–Inverse-Gamma / Student-$t$ Trend Regression (`2017–2026`)
Let $y_t = \text{Wage}_{\text{Dis}, t} - \text{Wage}_{\text{Non}, t}$ be the HLFS `15–64` median hourly wage gap (\$/hr) across $T = 10$ June quarters (`2017–2026`), and center time at $\bar{t} = 2021.5$ so $x_t = t - 2021.5$:

$$y_t = \beta_0 + \beta_1 x_t + \varepsilon_t, \qquad \varepsilon_t \stackrel{\text{iid}}{\sim} \mathcal{N}(0, \sigma^2), \qquad p(\beta_0, \beta_1, \sigma^2) \propto \frac{1}{\sigma^2}$$

Integrating out $\sigma^2$ analytically gives an exact **Student-$t$ marginal posterior** for the annual slope $\beta_1$ with $\nu = T - 2 = 8$ degrees of freedom:

$$\beta_1 \mid \mathbf{y} \sim t_{\nu = 8}\!\left(\hat{\beta}_1,\; \text{SE}(\hat{\beta}_1)^2\right), \qquad \hat{\beta}_1 = \frac{\sum_{t=1}^{10} x_t y_t}{\sum_{t=1}^{10} x_t^2}, \qquad \text{SE}(\hat{\beta}_1) = \sqrt{\frac{\sum_{t=1}^{10}(y_t - \hat{\beta}_0 - \hat{\beta}_1 x_t)^2}{8 \sum_{t=1}^{10} x_t^2}}$$

#### Step-by-Step Numerical Check (Validate by Hand)
Observed HLFS gaps (`2017–2026`): $\mathbf{y} = [-3.01, -1.98, -1.57, -2.00, -2.59, -4.49, -3.83, -2.56, -3.00, -2.65]$, $x_t \in \{-4.5, -3.5, \dots, +4.5\}$:
1. **Sum of squares of centered time:** $\sum x_t^2 = 2\big(0.5^2 + 1.5^2 + 2.5^2 + 3.5^2 + 4.5^2\big) = 2(41.25) = \mathbf{82.5}$.
2. **Posterior mean intercept ($\hat{\beta}_0$ at `2021.5`):** $\bar{y} = \frac{-27.68}{10} = \mathbf{-\$2.768/\text{hr}}$ (`−$2.77/hr`).
3. **Cross-product $\sum x_t y_t$:**
   $$(-4.5)(-3.01) + (-3.5)(-1.98) + \dots + (4.5)(-2.65) = 28.695 - 36.815 = \mathbf{-8.120}$$
4. **Exact slope ($\hat{\beta}_1$):** $\frac{-8.120}{82.5} = \mathbf{-\$0.0984/\text{hr/yr}}$ (`−$0.098/hr/yr`).
5. **Residual variance & Student-$t_8$ tail:** $\text{RSS} = 6.143 \implies s^2 = \frac{6.143}{8} = 0.7679 \implies \text{SE}(\hat{\beta}_1) = \sqrt{\frac{0.7679}{82.5}} = \mathbf{0.0965}$. With $t_{0.975, 8} = 2.306$, the 95% CrI is $-0.0984 \pm 2.306(0.0965) = \mathbf{[-\mathbf{\$0.321},\; +\mathbf{\$0.124}]/\text{hr/yr}}$, and $P(\beta_1 < 0 \mid \mathbf{y}) = F_{t_8}(+1.020) = \mathbf{0.831}$ (`83.1%`).

---

### B. Technical Findings

#### RR3 Credible-Interval Inflation (2023 Disabled NZSL Speakers, Smallest 5 Regions — Exact `1/3` Kernel)

| Region | Rounded Count $y_{\text{obs}}$ | Stated Pop $n_{\text{obs}}$ | Naive Beta 95% Width (pp) | RR3-Aware 95% Width (pp) | Width Inflation (%) |
| :--- | ---: | ---: | ---: | ---: | ---: |
| West Coast Region | 24 | 2,628 | 0.739 | 0.758 | **+2.6%** |
| Marlborough Region | 33 | 3,318 | 0.683 | 0.696 | **+1.9%** |
| Gisborne Region | 36 | 3,651 | 0.648 | 0.660 | **+1.8%** |
| Tasman Region | 42 | 3,498 | 0.728 | 0.740 | **+1.6%** |
| Nelson Region | 60 | 3,663 | 0.827 | 0.837 | **+1.2%** |
| *Benchmark small cell ($y = 6$)* | 6 | 2,628 | 0.389 | 0.424 | **+8.9%** |

![Bayesian Student-t Wage Gap Trend and Posterior Slope Density](./figures/nb02_fig3_wage_gap_student_t_posterior.png)

---

### C. Plain-English Explainer

- **RR3 Rounding Uncertainty:** Because Stats NZ rounds small counts to multiples of 3 to protect privacy, a published count of `24` NZSL speakers on the West Coast could actually be `22`, `23`, `24`, `25`, or `26`. Accounting for that extra fuzziness widens our uncertainty band by `+2.6%` at `y = 24` and by `+8.9%` at `y = 6`, preventing false precision on small-cell counts.
- **10-Year Wage Trend (Avoiding Money Illusion):** Looking only at un-deflated dollars per hour (`−\$0.098/hr/yr`, `P = 0.831`) creates an illusion of widening because economy-wide nominal wages grew `+46.7%` (`\$24.51 → \$35.96/hr`) over `2017–2026`. Measuring the **inflation-free relative percentage gap** (`−12.3%` in 2017 → `−7.4%` in 2026; slope `+0.076 pp/yr`, `P(widening) = 0.412`, `P(narrowing) = 0.588`) shows no structural widening over the decade—just a sharp temporary inflation squeeze in `2022–2023` (`−15.1%`) followed by recovery.

### D. Stakeholder "So What?"

- **Protect disabled pay progression during inflation shocks:** Disabled employees were hit hardest when nominal wages surged across the wider economy in `2021–2023`, indicating concentration in roles with weaker collective bargaining or slower pay-band adjustments.
- **Embed RR3-aware intervals in public dashboards:** Whenever Whaikaha publishes regional or territorial-authority disability breakdowns (such as NZSL speakers or youth sub-cohorts), RR3-aware intervals ensure ministerial advice never mistakes base-3 rounding jumps (`+3` or `−3`) for genuine demographic change.
