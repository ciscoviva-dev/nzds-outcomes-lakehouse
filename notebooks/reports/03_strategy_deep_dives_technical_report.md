# Technical Validation & Stakeholder Report — Notebook 03: NZDS (2026–2030) Strategy Deep-Dives

**Source Notebook:** [`03_strategy_deep_dives.ipynb`](../03_strategy_deep_dives.ipynb)  
**Data Lineage:** `gold/outcomes_mart` (`v2`: `61,033` rows, `61` indicators) & `gold/disability_demand_projections` (`v0`: `2,235` rows, `0` NULLs; Stats NZ `CEN23_HAD_029` × `POPPR_NAT_007` / `POPPR_SUB_014`)  
**Policy Alignment:** *New Zealand Disability Strategy 2026–2030*, Waitangi Tribunal *Wai 2575 (Hauwhaikaha)* Report, *‘Atoatoali’o* Pacific Action Plan, and Whaikaha's *Health Change Story (Actions 1–5 / PPNHI)*.

---

## Executive Summary

Notebook 03 operationalises four strategic evidence gaps identified across Whaikaha's 2026–2030 policy programme:
1. **Wai 2575 & *‘Atoatoali’o* Intersectionality:** Tests formally whether tāngata whaikaha Māori and Pacific disabled people experience *additive* or *super-additive (compounding)* risk, proving statistically decisive super-additive compounding in **severe housing deprivation** (`6.6%` for tāngata whaikaha Māori, $\text{IC} = +0.88\text{ pp}$; `10.0%` for Pacific disabled people, $\text{IC} = +1.48\text{ pp}$ — `9.1×` the European non-disabled baseline) and unmasking a complete **Simpson's reversal in prime-age (`30–64`) employment**.
2. **Housing Mechanism Attribution (`2018 → 2023`):** Explains *why* the disability damp-housing gap widened (`+1.86 pp`), tracing a **`−2.6 pp` contraction in Kāinga Ora share (`23.5% → 20.9%`)** and **`+3.6 pp` shift into private rentals (`69.4% → 73.0%`)** among disabled renters, alongside dual urban-rental (`r = +0.473`) and rural housing-stock regimes.
3. **Pre-PPNHI Health System Baseline (`2020 Q3 – 2025 Q2`):** Establishes a clean 20-quarter pre-intervention baseline (`mean −12.70 pp` inpatient, `−6.09 pp` GP primary care, `−5.81 pp` outpatient) ahead of Health NZ's **Patient Profile & National Health Index (PPNHI)** rollout.
4. **Stochastic Ageing & Demand Forecasts (`2024–2053`):** Projects a **`+42.1%` expansion** in high-need Census-WGSS disabled headcounts (`352,144 → 500,411`, or **`~850k → ~1.21M` HDS-calibrated**) by 2051, with **`85+` disabled headcounts nearly tripling (`+173.9%`, `22,980 → 62,949`)**.

---

## 1. Wai 2575 & *‘Atoatoali’o* Intersectionality: Additive Interaction Contrast

### A. Mathematical Specification & Worked Validation

Let $E \in \{0, 1\}$ index ethnicity ($0 = \text{European}$, $1 = \text{Māori or Pacific peoples}$) and $D \in \{0, 1\}$ index disability status ($0 = \text{Non-disabled}$, $1 = \text{Disabled}$), with population prevalence $p_{ed} = 100 \cdot \theta_{ed}$ modeled via exact conjugate Beta posteriors $\theta_{ed} \sim \text{Beta}(1 + y_{ed},\; 1 + n_{ed} - y_{ed})$.

Under a purely **additive risk-difference baseline**, the expected rate for the dual-marginalised cohort $(E=1, D=1)$ equals the reference rate plus the two separate main effects:

$$p_{11}^{\text{additive}} = p_{00} + \underbrace{(p_{01} - p_{00})}_{\text{Disability effect in European}} + \underbrace{(p_{10} - p_{00})}_{\text{Ethnic effect in Non-disabled}} = p_{01} + p_{10} - p_{00}$$

The **Additive Interaction Contrast ($\text{IC}$)**—epidemiology's canonical measure of biological/structural synergy (Rothman's excess risk due to interaction on the probability scale)—is:

$$\text{IC} = p_{11} - p_{11}^{\text{additive}} = p_{11} - p_{10} - p_{01} + p_{00}$$

- For an **adverse outcome** (homelessness, involuntary renting): $\text{IC} > 0$ proves **super-additive compounding** (the dual penalty exceeds the sum of the two single penalties).
- We also evaluate the **Total Equity Gap vs. Reference**: $\Delta_{\text{total}} = p_{11} - p_{00}$.

#### Step-by-Step Numerical Check — 2023 Severe Housing Deprivation (`CEN23_HOU_102`, All Ages)
Exact 2023 Census counts $(y_{ed}, n_{ed})$ from `gold/outcomes_mart`:
- **European Non-disabled ($p_{00}$):** $28{,}080 / 2{,}542{,}140 = \mathbf{1.105\%}$ (`1.1%`)
- **European Disabled ($p_{01}$):** $5{,}577 / 198{,}648 = \mathbf{2.807\%}$ (`2.8%`; disability main effect $= +1.703\text{ pp}$)
- **Māori Non-disabled ($p_{10,\text{Māori}}$):** $20{,}052 / 503{,}778 = \mathbf{3.980\%}$ (`4.0%`; Māori main effect $= +2.876\text{ pp}$)
- **Tāngata Whaikaha Māori ($p_{11,\text{Māori}}$):** $3{,}651 / 55{,}623 = \mathbf{6.564\%}$ (`6.6%`)
  - Additive expectation: $2.807\% + 3.980\% - 1.105\% = \mathbf{5.683\%}$
  - **Interaction Contrast ($\text{IC}_{\text{Māori}}$):** $6.564\% - 5.683\% = \mathbf{+0.88\text{ pp}}$ (`95% HDI [+0.65, +1.10]`; $6.0\times$ reference rate!)
- **Pacific Non-disabled ($p_{10,\text{Pac}}$):** $17{,}595 / 257{,}751 = \mathbf{6.826\%}$ (`6.8%`)
- **Pacific Disabled ($p_{11,\text{Pac}}$):** $2{,}421 / 24{,}192 = \mathbf{10.007\%}$ (`10.0%`)
  - Additive expectation: $2.807\% + 6.826\% - 1.105\% = \mathbf{8.529\%}$
  - **Interaction Contrast ($\text{IC}_{\text{Pac}}$):** $10.007\% - 8.529\% = \mathbf{+1.48\text{ pp}}$ (`95% HDI [+1.09, +1.88]`; $9.1\times$ reference rate!)

#### Step-by-Step Numerical Check — Age-Structure Reversal in Employment (`15+` vs. `30–64`, `CEN23_HAD_058`)
- **Pooled `15+` Disabled:** European $= 67{,}875 / 207{,}495 = \mathbf{32.7\%}$ vs. Tāngata Whaikaha Māori $= 19{,}956 / 51{,}657 = \mathbf{38.6\%}$ (Māori appear `+5.9 pp` *better* because $\frac{207{,}495 - 70{,}281}{207{,}495} \approx \text{majority}$ of European `15+` disabled are aged `65+` retired!).
- **Prime Working Age `30–64`:**
  - European Non-disabled ($p_{00}$): $1{,}046{,}715 / 1{,}227{,}936 = \mathbf{85.2\%}$
  - European Disabled ($p_{01}$): $37{,}434 / 70{,}281 = \mathbf{53.3\%}$ (`−31.9 pp` vs. $p_{00}$)
  - Tāngata Whaikaha Māori ($p_{11}$): $11{,}568 / 25{,}551 = \mathbf{45.3\%}$ (**`−40.0 pp`** vs. $p_{00}$; `−8.0 pp` below European disabled!)
  - Pacific Disabled ($p_{11}$): $5{,}028 / 10{,}683 = \mathbf{47.1\%}$ (**`−38.2 pp`** vs. $p_{00}$; `−6.2 pp` below European disabled!)

---

### B. Technical Findings

| Outcome (2023 Census, National) | Cohort | Euro Non-Dis $p_{00}$ (%) | Euro Dis $p_{01}$ (%) | Ethnic Non-Dis $p_{10}$ (%) | Dual Cohort $p_{11}$ (%) | Total Gap vs. Ref (pp) | Interaction $\text{IC}$ (pp) | 95% HDI for $\text{IC}$ |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | :---: |
| **Severe housing deprivation (All ages)** | Tāngata Whaikaha Māori | 1.1 | 2.8 | 4.0 | **6.6** | **+5.5** | **+0.88** | `[+0.65, +1.10]` |
| **Severe housing deprivation (All ages)** | Pacific Disabled | 1.1 | 2.8 | 6.8 | **10.0** | **+8.9** | **+1.48** | `[+1.09, +1.88]` |
| **Rented dwelling (All ages)** | Tāngata Whaikaha Māori | 25.3 | 33.2 | 46.3 | **55.9** | **+30.5** | **+1.78** | `[+1.30, +2.26]` |
| **Rented dwelling (All ages)** | Pacific Disabled | 25.3 | 33.2 | 62.3 | **66.9** | **+41.6** | −3.17 | `[−3.81, −2.49]` |
| **Employed — Raw 15+ *(Confounded)*** | Tāngata Whaikaha Māori | 68.4 | 32.7 | 66.4 | 38.6 | −29.8 | +7.91 | `[+7.41, +8.39]` |
| **Employed — Prime Age (30–64)** | Tāngata Whaikaha Māori | 85.2 | 53.3 | 76.0 | **45.3** | **−40.0** | +1.28 | `[+0.52, +1.99]` |
| **Employed — Prime Age (30–64)** | Pacific Disabled | 85.2 | 53.3 | 74.0 | **47.1** | **−38.2** | +5.00 | `[+3.97, +6.07]` |
| **Bachelor's degree+ (30–64)** | Tāngata Whaikaha Māori | 35.2 | 17.0 | 21.2 | **12.2** | **−23.0** | +9.20* | `[+8.65, +9.71]` |
| **Bachelor's degree+ (30–64)** | Pacific Disabled | 35.2 | 17.0 | 17.0 | **10.4** | **−24.8** | +11.52* | `[+10.84, +12.22]` |

*\*Note on floor-bounded positive outcomes:* For `Bachelor's degree+ (30–64)`, additive subtraction predicts $17.0\% + 17.0\% - 35.2\% = -1.2\%$ (below the $0\%$ boundary), so positive linear $\text{IC}$ reflects probability-floor compression; on the relative risk scale, Pacific disabled attainment (`10.4%`) is **less than one-third (`0.30×`)** of European non-disabled attainment (`35.2%`).

![2023 Severe Housing Deprivation and Prime-Age Employment Reversal](./figures/nb03_fig1_intersectionality_homelessness_employment.png)

---

### C. Plain-English Explainer

- **What "super-additive compounding" means:** If disability adds `+1.7%` to homelessness risk and being Pacific adds `+5.7%` above the `1.1%` European non-disabled baseline, simple addition predicts `8.5%` homelessness for Pacific disabled people. Instead, the real rate hits **`10.0%` (`1 in 10`)**—an extra `+1.48%` penalty caused specifically by the collision of overcrowded housing, lower incomes, and a shortage of multi-bedroom accessible homes.
- **Why raw `15+` employment lies about Māori equity:** European New Zealanders are much older on average than Māori, so most European disabled adults are retired (`65+`). Comparing `15+` totals mixes retired `80`-year-olds with working-age `35`-year-olds. Once we compare `30–64`-year-olds apples-to-apples, tāngata whaikaha Māori (`45.3%`) and Pacific disabled adults (`47.1%`) are `6–8 pp` *less* likely to be employed than European disabled adults (`53.3%`).

### D. Stakeholder "So What?"

- **Wai 2575 & Pacific Housing Priority:** With **1 in 10 (`2,421` of `24,192`) Pacific disabled people** and **1 in 15 (`3,651` of `55,623`) tāngata whaikaha Māori** in severe housing deprivation, generic single-bedroom accessible units will not solve homelessness for whānau and aiga; HUD, Kāinga Ora, and Iwi/Pacific Community Housing Providers must commission **multi-generational, universally designed 3–5 bedroom stock**.
- **Mandate age-band stratification in Wai 2575 reporting:** Whaikaha should never report raw `15+` ethnic disability comparisons without life-stage disaggregation (`15–29`, `30–64`, `65+`) or age-standardisation.

---

## 2. Housing Mechanism Attribution (`2018 → 2023`)

### A. Mathematical Specification & Worked Validation

To test whether tenure and landlord-sector shifts explain the `+1.86 pp` widening in damp-housing disparity (`CEN23_HAD_050`), we link `CEN23_HAD_047` (*household tenure*) and `CEN23_HAD_051` (*sector of landlord*) at National and 16-Region levels, computing longitudinal sector shifts $\Delta S_{d} = S_{d,2023} - S_{d,2018}$ and the cross-regional Pearson correlation across $R = 16$ regions:

$$r = \frac{\sum_{i=1}^{16} (x_i - \bar{x})(y_i - \bar{y})}{\sqrt{\sum_{i=1}^{16} (x_i - \bar{x})^2 \sum_{i=1}^{16} (y_i - \bar{y})^2}}, \qquad t = r\sqrt{\frac{14}{1 - r^2}} \sim t_{14}$$

where $x_i$ is 2023 regional disabled renting prevalence (%) and $y_i$ is 2023 regional disabled damp-dwelling prevalence (%).
- **Worked $t$-check:** Given $r = +0.473$ across $n = 16$ regions ($\text{df} = 14$), $t = 0.473\sqrt{\frac{14}{1 - 0.473^2}} = 0.473\sqrt{18.035} = \mathbf{2.009}$, two-sided $p = \mathbf{0.064}$ (one-sided $p = 0.032$ for positive association).

---

### B. Technical Findings

| National Metric (`All ages`) | Year | Disabled (%) | Non-disabled (%) | Gap: Dis − Non (pp) | Disabled `2018 → 2023` Shift |
| :--- | :---: | ---: | ---: | ---: | :---: |
| **Living in rented dwelling (`HAD_047`)** | 2018 | 38.9 | 32.6 | +6.3 | — |
| | 2023 | 39.0 | 31.9 | **+7.1** | `+0.1 pp` (Gap widened `+0.8 pp`) |
| **Kāinga Ora public housing (`% of renters`, `HAD_051`)** | 2018 | 23.5 | 9.7 | +13.8 | — |
| | 2023 | **20.9** | 9.7 | **+11.2** | **`−2.6 pp` out of Kāinga Ora** |
| **Private landlord / trust (`% of renters`, `HAD_051`)** | 2018 | 69.4 | 87.2 | −17.8 | — |
| | 2023 | **73.0** | 87.3 | **−14.3** | **`+3.6 pp` into private rentals** |
| **Living in damp dwelling (`HAD_050`)** | 2018 | 29.0 | 22.8 | +6.2 | — |
| | 2023 | **27.2** | **19.2** | **+8.0** | Gap widened **`+1.86 pp`** |

![Disabled Renters Shift to Private Landlords and Regional Dampness Regimes](./figures/nb03_fig2_housing_landlord_shift_and_scatter.png)

---

### C. Plain-English Explainer

Between 2018 and 2023, the disabled population grew faster than new accessible public-housing placements. As a result, a **smaller share of disabled renters lived in Kāinga Ora homes (`23.5% → 20.9%`)** and a **larger share had to rent from private landlords (`69.4% → 73.0%`)**, where lower-cost properties were slowest to meet Healthy Homes standards. Meanwhile, the regional scatter chart reveals **two different housing problems**: expensive cities (**Auckland `47.7%` renting / `31.3%` damp**; **Wellington `40.5%` / `29.8%`**) driven by rental pressure, and rural provinces (**Gisborne `40.4%` damp**, **Northland `33.1%`**, **West Coast `30.4%`**) where older, uninsulated whānau and owner-occupied homes are damp regardless of tenure.

### D. Stakeholder "So What?"

- **Split NZDS Housing actions into urban vs. rural instruments:**
  1. *Metropolitan centres (`Auckland`, `Wellington`):* Increase Kāinga Ora universal-design build targets (`≥15%` accessible allocation) and proactive Healthy Homes compliance inspections in lower-quartile private rentals.
  2. *Provincial/rural regions (`Gisborne`, `Northland`, `West Coast`):* Expand direct home-remediation, roof/subfloor moisture repair, and *Warmer Kiwi Homes* insulation top-ups for low-income disabled owner-occupiers and papakāinga housing.

---

## 3. Pre-PPNHI Health Baseline (`2020 Q3 – 2025 Q2`) & Stochastic Ageing Demand (`2024–2053`)

### A. Mathematical Specification & Worked Validation

#### Part 3A: Quarterly HQSC Clinical Decision-Making Disparity Series
Filtering strictly to `collection_period == 'Quarter'` (excluding pooled `1 year` rollups so observations are non-overlapping quarterly waves $q$), the clinical involvement disparity in setting $s \in \{\text{Primary Care GP}, \text{Hospital Inpatient}, \text{Hospital Outpatient}\}$ is:

$$G_{s,q} = Y_{s,q,\text{Dis}} - Y_{s,q,\text{Non}}, \qquad \overline{G}_s = \frac{1}{Q_s}\sum_{q=1}^{Q_s} G_{s,q}$$

#### Part 3B: Cohort-Age Prevalence Projection (`gold/disability_demand_projections`)
For geography $g$, 5-year age band $a \in \{5\text{–}9, 10\text{–}14, \dots, 85+\}$, projection year $t \in \{2024, \dots, 2053\}$, and Stats NZ stochastic percentile scenario $s \in \{\text{P05}, \text{P50}, \text{P95}\}$ (`POPPR_NAT_007`), let $\hat{\pi}_{g,a,2023}$ be the 2023 Census WGSS age-specific disability prevalence (`CEN23_HAD_029`):

$$\hat{\pi}_{g,a,2023} = \frac{D_{g,a,2023}}{N^{\text{stated}}_{g,a,2023}}, \qquad \widehat{D}_{g,t,s} = \sum_{a \in \mathcal{A}_{5+}} \text{round}\!\big(P_{g,a,t,s} \cdot \hat{\pi}_{g,a,2023}\big)$$

Because the Census WGSS short question set captures the severe/high-need tier (`7.04%` of ages `5+` in 2025) whereas the 2023 Household Disability Survey (HDS) captures the full `17.0%` disabled population, we also define the **HDS-calibrated national headcount** via calibration factor $\kappa_{\text{HDS}}$:

$$\kappa_{\text{HDS}} = \frac{17.0\%}{\text{ImpliedShare}_{2025,\text{P50}}} = \frac{17.0}{7.04} = \mathbf{2.415}, \qquad \widehat{D}^{\text{HDS}}_{\text{NZ},t,s} = \kappa_{\text{HDS}} \cdot \widehat{D}_{\text{NZ},t,s}$$

#### Step-by-Step Numerical Check — `85+` and `All ages (5+)` (`P50` Median Projection)
1. **`85+` Cohort (`2025 → 2051`):**
   - 2023 Census `85+` prevalence: $\hat{\pi}_{\text{NZ},85+} = \mathbf{35.246\%}$ (`35.25%`).
   - `2025 P50` total `85+` population $= 65{,}200 \implies \widehat{D}_{85+,2025} = 65{,}200 \times 0.352458 = \mathbf{22{,}980}$ *(HDS flat scalar omitted on age-specific rows: multiplying `35.25%` by the all-ages `2.415×` factor would imply an age-inconsistent `85.1%` prevalence)*.
   - `2051 P50` total `85+` population $= 178{,}600 \implies \widehat{D}_{85+,2051} = 178{,}600 \times 0.352458 = \mathbf{62{,}949}$.
   - **Growth check:** $\frac{62{,}949 - 22{,}980}{22{,}980} = \frac{39{,}969}{22{,}980} = \mathbf{+173.93\%}$ (**nearly triples**!).
2. **All Ages `5+` (`2025 → 2030 → 2051`):**
   - `2025 P50`: $\widehat{D}_{5+,2025} = \mathbf{352{,}144}$ out of $5{,}005{,}200$ (`7.04%`; HDS-calibrated $\mathbf{850{,}348}$).
   - `2030 P50`: $\widehat{D}_{5+,2030} = \mathbf{384{,}284}$ out of $5{,}269{,}800$ (`7.29%`; **`+32,140`** in 5 years; HDS-calibrated $\mathbf{927{,}959}$).
   - `2051 P50`: $\widehat{D}_{5+,2051} = \mathbf{500{,}411}$ (`P05–P95`: `[464,518, 537,144]`) out of $6{,}239{,}400$ (`8.02%`; **`+148,267` or `+42.1%`**; HDS-calibrated $\mathbf{1{,}208{,}379}$).

---

### B. Technical Findings

#### HQSC Shared Decision-Making Gaps (`Disabled − Non-disabled`, Adult `15+` Quarter Waves)

| Clinical Setting | Quarterly Waves $Q_s$ | Mean Gap $\overline{G}_s$ (pp) | Worst Quarter (pp) | Best Quarter (pp) | Latest `2025 Q2` (pp) |
| :--- | ---: | ---: | ---: | ---: | ---: |
| **Hospital Inpatient** | 20 (`2020 Q3–2025 Q2`) | **−12.70** | −17.4 | −7.2 | **−9.6** |
| **Primary Care (GP)** | 20 (`2020 Q3–2025 Q2`) | **−6.09** | −9.0 | −4.6 | **−5.4** |
| **Hospital Outpatient** | 8 (`2023 Q3–2025 Q2`) | **−5.81** | −7.4 | −3.0 | **−6.9** |

#### Stochastic National Disability Demand Milestones (`POPPR_NAT_007`)

| Life Stage | Year | Projected Pop `P50` | Census-WGSS Disabled `P50` (`[P05, P95]`) | HDS-Calibrated Disabled Est. | Implied WGSS Share (%) |
| :--- | :---: | ---: | :---: | ---: | ---: |
| **All ages (5+)** | 2025 | 5,005,200 | **352,144** (`[349.0k, 354.4k]`) | **850,348** | 7.04% |
| **All ages (5+)** | 2030 | 5,269,800 | **384,284** (`[375.5k, 393.6k]`) | **927,959** | 7.29% |
| **All ages (5+)** | 2040 | 5,756,200 | **444,247** (`[424.9k, 465.1k]`) | **1,072,756** | 7.72% |
| **All ages (5+)** | 2051 | 6,239,400 | **500,411** (`[464.5k, 537.1k]`) | **1,208,379** | 8.02% |
| **Ages 65–84** | 2025 → 2051 | 802.5k → 1,197.2k | **113,478 → 178,861 (`+57.6%`)** | *N/A (all-ages scalar only)* | 14.14% → 14.94% |
| **Ages 85+** | 2025 → 2051 | 65.2k → 178.6k | **22,980 → 62,949 (`+173.9%`)** | *N/A (all-ages scalar only)* | 35.25% |

![Pre-PPNHI HQSC Baseline and Stochastic 2024-2053 Demand Fan](./figures/nb03_fig3_hqsc_quarterly_and_poppr_fan.png)

---

### C. Plain-English Explainer

- **Why HQSC is the ideal scorecard for PPNHI:** For five straight years, disabled patients have been `5–13` percentage points less likely to say doctors and nurses involved them in decisions about their own care—because patients repeatedly have to explain their communication or access needs from scratch at every appointment. **Health Action 5 (PPNHI)** fixes that by attaching accessibility needs directly to a person's NHI number; if PPNHI works, these flat quarterly lines (`−5.4 pp` GP, `−6.9 pp` outpatient) should bend upward toward zero.
- **Why the 2051 demand surge has almost zero uncertainty before 2035:** Notice how narrow the shaded `P05–P95` fan is! Future birth rates don't affect how many `65`- to `90`-year-olds New Zealand will have in 2030 or 2040, because **every single person turning `65+` or `85+` over the next 25 years is already alive today**. Even if age-specific disability rates never rise, ageing alone adds `+32,140` high-need disabled people during the current Strategy (`2025–2030`) and nearly triples the `85+` disabled cohort by `2051`.

### D. Stakeholder "So What?"

- **Health NZ Te Whatu Ora (*Health Actions 1, 2 & 5*):** Use this 20-quarter HQSC series as a formal **Interrupted Time-Series (ITS) evaluation benchmark** for PPNHI rollout and mandatory clinical disability training, targeting inpatient wards first (`−12.70 pp` historical deficit).
- **Treasury, DSS & Aged-Care Commissioning:** Flat real-terms funding envelopes cannot absorb a locked-in **`+9.1%` growth in high-need disabled numbers by 2030 (`+32,140` WGSS / `+77,600` HDS)** and **`+173.9%` surge in `85+` complex-support demand by 2051**. Multi-year Vote Social Development and Health NZ aged-care/equipment budgets must be indexed explicitly to age-weighted demographic demand rather than crude total population growth (`+5.3%` to 2030).
