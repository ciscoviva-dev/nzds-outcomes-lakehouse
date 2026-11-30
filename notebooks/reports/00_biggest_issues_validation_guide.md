# Biggest Issues — Validation Guide

Use this guide to check every headline number behind the **"biggest issues"** summary. All three notebooks are built deterministically (`seed = 2026`) against **`gold/outcomes_mart` (`Delta v2`: `61,033` rows, `61` indicators)** and **`gold/disability_demand_projections` (`Delta v0`: `2,235` rows)** via the versioned scripts in [`../build/`](../build/).

Each claim below points to:
- **Notebook cell**: the 0-based cell index and execution counter `In[n]`. **Every headline figure is now printed directly in the code cell's `stdout`** (none rely solely on chart labels).
- **Report section**: where the worked arithmetic is laid out step by step so you can redo it by hand.
- **Figure**: the chart exported from that cell to `./figures/`.
- **Evidence strength**: what the data directly proves (✅) vs. policy/causal interpretation or modelling assumptions (⚠️), which are now also stated inline in the notebooks.

> [!IMPORTANT]
> **How to validate in Excel or Jupyter:**
> - **Excel (live formulas):** open [`nzds_calculations_validation.xlsx`](./nzds_calculations_validation.xlsx). Tab `00_Index_CrossRef` reconciles 31 headline metrics via live Excel formulas (`SUM`, `SUMPRODUCT`, `BETAINV`, `NORMDIST`, `TINV`, `TDIST`, `PEARSON`, `ROUND`) against every notebook cell and report section (`Tab 01`–`Tab 06`).
> - **Jupyter / Rebuild from scratch:** open any notebook in Jupyter / VS Code and inspect the listed `In[n]` output, or run `python build\run_all.py` from `dashboard/notebooks/` to re-execute all three notebooks, rebuild the Excel workbook, and re-export all 10 PNG figures.

---

## Part 1: Outcome Issues

### Issue 1: Economic exclusion starting in adolescence

| Claim | Value | Where to verify (notebook `stdout`) | Report |
| :--- | :--- | :--- | :--- |
| Adult employment gap, `15+` (widest in framework) | `23.4%` vs `69.3%` = **−45.9 pp** | [NB01](../01_nzds_exploratory_data_analysis.ipynb) **Cell 10 `In[4]`**, first row of "Top 8" table & `age_check` table | [Report 01 §2](./01_eda_technical_report.md) |
| Working-age employment gap, `15–64` | `38.2%` vs `78.5%` = **−40.3 pp** | NB01 **Cell 10 `In[4]`**, `Working-age (15–64) vs Pooled (15+) Check` table | Report 01 §2 |
| Youth (`15–24`) employment, education or training | `47.9%` vs `84.2%` = **−36.3 pp** | NB01 **Cell 10 `In[4]`**, row 2 of "Top 8" table | Report 01 §2 |
| Feeling safe at school (`13–19`) | `45.7%` vs `73.2%` = **−27.5 pp** | NB01 **Cell 10 `In[4]`**, row 4 of "Top 8" table | Report 01 §2 |
| School qualification or higher | `65.0%` vs `84.4%` = **−19.4 pp** | NB01 **Cell 10 `In[4]`**, row 7 of "Top 8" table | Report 01 §2 |
| Hourly wage gap, 2022 peak to 2026 (`15–64`) | **−\$4.49/hr (−15.1%)** to **−\$2.65/hr (−7.4%)** | NB01 **Cell 20 `In[8]`**, HLFS table (`gap_dollars`, `gap_pct`) | [Report 01 §4](./01_eda_technical_report.md) |
| Hourly wage gap trend (`2017–2026`, `15–64`) | **Relative `%` (inflation-free):** `+0.076 pp/yr`, 95% CrI `[−0.686, +0.838]`, **P(widening) = 0.412** *(Nominal `$/hr`: `−$0.098/hr/yr`, P = 0.831 — confounded by +46.7% wage inflation)* | [NB02](../02_bayesian_disparity_modelling.ipynb) **Cell 15 `In[6]`**, last 3 lines of output | [Report 02 §4, step-by-step check](./02_bayesian_modelling_technical_report.md) |

**Figures:** `figures/nb01_fig2_baseline_disparities.png`, `figures/nb01_fig4_regional_heatmap_and_wages.png`, `figures/nb02_fig3_wage_gap_student_t_posterior.png`

**Evidence strength (also noted in NB01 Cell 11 & NB02 Cell 16):**
- ✅ **Shown by the data:** the magnitude of each cross-sectional disparity and the 10-year HLFS wage series.
- ⚠️ **Interpretation (not tested longitudinally):** linking school safety (`YHWS`), youth EET (`HLFS 15–24`), and adult employment (`HLFS 15–64`) connects separate cross-sectional cohorts rather than following one longitudinal panel.
- ⚠️ **No structural relative widening (`P = 0.412`):** while the nominal dollar gap appears to drift wider (`P = 0.831`), that slope is mechanically stretched by `+46.7%` nominal wage inflation (`$24.51 → $35.96/hr`); on an inflation-free percentage scale (`−12.3% → −7.4%`), the 95% CrI `[−0.686, +0.838]` spans zero with `P(narrowing) = 0.588`.

---

### Issue 2: Worsening housing quality and compounding homelessness

| Claim | Value | Where to verify (notebook `stdout`) | Report |
| :--- | :--- | :--- | :--- |
| National damp-housing gap, `2018 → 2023` | `+6.17` to `+8.03` = **+1.86 pp**, HDI `[+1.59, +2.13]`, **P = 1.0000** | [NB02](../02_bayesian_disparity_modelling.ipynb) **Cell 10 `In[4]`**, `New Zealand` row | [Report 02 §3, step-by-step check](./02_bayesian_modelling_technical_report.md) |
| Regional Councils where damp gap widened with `P ≥ 0.95` | **10 of 16** *(Marlborough sits at `P = 0.9458`)* | NB02 **Cell 10 `In[4]`**, last line (`Regional Councils with P(gap worsened) >= 0.95: 10 of 16`) | Report 02 §3 table |
| Severe housing deprivation, tāngata whaikaha Māori | **6.6%**, IC **+0.88 pp** `[+0.65, +1.10]`, `6.0×` ref | [NB03](../03_strategy_deep_dives.ipynb) **Cell 5 `In[2]`**, row 1 | [Report 03 §1, step-by-step check](./03_strategy_deep_dives_technical_report.md) |
| Severe housing deprivation, Pacific disabled | **10.0%**, IC **+1.48 pp** `[+1.09, +1.88]`, `9.1×` ref | NB03 **Cell 5 `In[2]`**, row 2 | Report 03 §1 |
| Disabled renters: Kāinga Ora share down, private landlord share up | `23.5% → 20.9%` (**−2.6 pp**); `69.4% → 73.0%` (**+3.6 pp**) | NB03 **Cell 10 `In[4]`**, national housing table | [Report 03 §2](./03_strategy_deep_dives_technical_report.md) |
| Regional correlation between disabled renting and dampness | **r = +0.473, two-sided p = 0.064** | NB03 **Cell 10 `In[4]`**, correlation output line | Report 03 §2 (`t = 2.009`) |
| Regional hotspots (Gisborne `40.4%` damp, Northland `33.1%`, Auckland `47.7%` renting / `31.3%` damp, West Coast `30.4%`, Wellington `40.5%` / `29.8%`) | printed in table | NB03 **Cell 10 `In[4]`**, `2023 Regional Disabled Housing Profile` table | Report 03 §2 |

**Figures:** `figures/nb02_fig2_damp_housing_did_forest.png`, `figures/nb03_fig1_intersectionality_homelessness_employment.png`, `figures/nb03_fig2_housing_landlord_shift_and_scatter.png`

**Evidence strength (also noted in NB03 Cells 6 & 11):**
- ✅ **Shown by the data:** the national and 10-region widening of the damp-housing gap and super-additive homelessness compounding (`IC > 0`).
- ⚠️ **Descriptive macro co-movement:** Census tables do not cross-tabulate `disability × tenure × dampness` at person level, so the shift into private rentals is descriptive co-movement rather than proven individual-level mediation, and the 16-region ecological correlation (`p = 0.064`) is suggestive rather than significant at `5%`.
- ⚠️ **Outcome specificity:** for Pacific disabled people, rented-dwelling concentration (`66.9%`) is high in level (`+41.6 pp` vs. ref) but **sub-additive (`IC = −3.17 pp`)** because non-disabled Pacific renting is already `62.3%`.

---

### Issue 3: Ageing demand that is already locked in

| Claim | Value | Where to verify (notebook `stdout`) | Report |
| :--- | :--- | :--- | :--- |
| Census-WGSS disabled population (`P50`), `2025 → 2030 → 2051` | **352,144 → 384,284 → 500,411** (`+32,140` to 2030; `+42.1%` to 2051) | [NB03](../03_strategy_deep_dives.ipynb) **Cell 15 `In[6]`**, `All ages (5+)` rows | [Report 03 §3, step-by-step check](./03_strategy_deep_dives_technical_report.md) |
| `2051` stochastic `P05–P95` range (`All ages 5+`) | **`[464,518, 537,144]`** | NB03 **Cell 15 `In[6]`**, `P05` and `P95` columns on `All ages (5+) 2051` | Report 03 §3 table |
| Disabled population aged `85+` (`P50`), `2025 → 2051` | **22,980 → 62,949 (+173.9%)** | NB03 **Cell 15 `In[6]`**, `85 years and over` rows | Report 03 §3 (`178,600 × 0.352458`) |
| HDS-calibrated national total (`P50`) | **850,348 → 1,208,379** (factor `2.41×`) | NB03 **Cell 15 `In[6]`**, `hds_calibrated_P50` column | Report 03 §3 ($\kappa = 17.0 / 7.04$) |

**Figure:** `figures/nb03_fig3_hqsc_quarterly_and_poppr_fan.png` (right-hand panel)

**Evidence strength (also noted in NB03 Cell 16):**
- ✅ **Shown by the data:** exact cohort-age arithmetic in `pipeline/nzds_pipeline/sql/gold_population_projections.sql`.
- ⚠️ **Constant-prevalence assumption:** holds 2023 age-specific disability rates constant to isolate demographic ageing, and uses a flat `2.41×` scalar for HDS calibration.

---

### Issue 4: Persistent exclusion from clinical decisions

| Claim | Value | Where to verify (notebook `stdout`) | Report |
| :--- | :--- | :--- | :--- |
| Inpatient shared decision-making gap (`20` quarters) | mean **−12.70 pp**, latest **−9.6 pp** | [NB03](../03_strategy_deep_dives.ipynb) **Cell 15 `In[6]`**, HQSC Quarter summary table | [Report 03 §3 (Part 3A)](./03_strategy_deep_dives_technical_report.md) |
| Primary care GP gap (`20` quarters) | mean **−6.09 pp**, latest **−5.4 pp** | NB03 **Cell 15 `In[6]`** | Report 03 §3 |
| Hospital outpatient gap (`8` quarters since `2023 Q3`) | mean **−5.81 pp**, latest **−6.9 pp** | NB03 **Cell 15 `In[6]`** | Report 03 §3 |
| High or very high psychological distress (`2023/24`) | `33.0%` vs `11.2%` = **+21.8 pp** (`2.95×`) | [NB01](../01_nzds_exploratory_data_analysis.ipynb) **Cell 10 `In[4]`**, row 6 of "Top 8" table | Report 01 §2 |

**Figures:** `figures/nb03_fig3_hqsc_quarterly_and_poppr_fan.png` (left-hand panel), `figures/nb01_fig2_baseline_disparities.png`

**Evidence strength (also noted in NB03 Cell 16):**
- ✅ **Shown by the data:** persistent negative involvement gaps across all 20 quarterly survey waves.
- ⚠️ **Policy hypothesis:** attributing those gaps to missing NHI accessibility flags is the intervention mechanism PPNHI will test prospectively.

---

## Part 2: Measurement Issues

### Issue 5: Age confounding (Simpson's paradox)

| Claim | Value | Where to verify (notebook `stdout`) | Report |
| :--- | :--- | :--- | :--- |
| Crime victimisation: crude vs age-standardised | **+0.58 pp** vs **+10.37 pp** (`17.9×`) | [NB01](../01_nzds_exploratory_data_analysis.ipynb) **Cell 15 `In[6]`**, row 1 | [Report 01 §3, step-by-step check](./01_eda_technical_report.md) |
| Trust in the justice system: crude vs age-standardised | `−1.81` vs **−8.19 pp** (`4.5×`) | NB01 **Cell 15 `In[6]`**, row 3 | Report 01 §3 table |
| Only 5 of 45 baseline indicators are age-standardised | **5 of 45** | NB01 **Cell 15 `In[6]`**, first output line (`Baseline indicators publishing Age-standardised series: 5 of 45`) | Report 01 §3 |
| Ethnic ranking reverses (`15+` vs `30–64` employment) | `15+`: Māori `38.6%` > Euro `32.7%`; `30–64`: Māori **45.3%**, Pacific **47.1%** < Euro **53.3%** | [NB03](../03_strategy_deep_dives.ipynb) **Cell 5 `In[2]`**, `Employed — Raw 15+` vs `Prime working age (30–64)` rows | [Report 03 §1, step-by-step check](./03_strategy_deep_dives_technical_report.md) |

**Figures:** `figures/nb01_fig3_simpsons_paradox_age_std.png`, `figures/nb03_fig1_intersectionality_homelessness_employment.png` (right-hand panel)

---

### Issue 6: Suppression erases disabled and minoritised cohorts unevenly

| Claim | Value | Where to verify (notebook `stdout`) | Report |
| :--- | :--- | :--- | :--- |
| Every NULL `value` maps 1-to-1 to `'S'` (`Delta v2`) | **13,084 / 13,084** (`47,949` populated + `13,084` `'S'` = `61,033` rows; `0` off-diagonal) | [NB01](../01_nzds_exploratory_data_analysis.ipynb) **Cell 5 `In[2]`**, crosstab (also verified in NB03 **Cell 2 `In[1]`**) | [Report 01 §1](./01_eda_technical_report.md) |
| All baseline suppressions are in the Disabled group | **109 Disabled / 0 Non-disabled** (`47` Pacific Peoples) | NB01 **Cell 5 `In[2]`**, baseline suppression dicts | Report 01 §1 table |
| Extended Census suppression rate by ethnicity (`v2`) | MELAA **45.4%**, Pacific **30.0%**, Asian **29.0%**, Māori **18.7%**, European **15.0%** | NB01 **Cell 5 `In[2]`**, extended ethnicity table | Report 01 §1 (`2,459 / 8,186`) |

**Figure:** `figures/nb01_fig1_suppression_equity.png`

---

### Issue 7: Small-area noise, RR3 rounding, and WGSS vs HDS definitions

| Claim | Value | Where to verify (notebook `stdout`) | Report |
| :--- | :--- | :--- | :--- |
| Empirical-Bayes hyperprior (Pacific disabled `15+`) | $\hat{\alpha}_0 = 53.20,\; \hat{\beta}_0 = 70.92$ (mean `42.9%`, pseudo-$N$ `124.1`) | [NB02](../02_bayesian_disparity_modelling.ipynb) **Cell 5 `In[2]`**, first output line | [Report 02 §2, step-by-step check](./02_bayesian_modelling_technical_report.md) |
| Nelson shrinkage vs Auckland stability | Nelson `60.0% → 48.5%` (**−11.5 pp**, $n=60$); Auckland `34.0% → 34.1%` ($n=14,115$) | NB02 **Cell 5 `In[2]`**, regional table | Report 02 §2 |
| Regions worse than national Pacific gap (`−27.2 pp`) | Wellington **P = 0.972**, Auckland **P = 0.842** | NB02 **Cell 5 `In[2]`**, `p_worse_than_nz` column | Report 02 §2 table |
| RR3 widening of 95% credible intervals (exact `1/3` kernel) | **+1.2% to +2.6%** ($y = 24\text{–}60$); **+8.9%** at benchmark $y = 6$ | NB02 **Cell 15 `In[6]`**, RR3 table (including `Benchmark small cell (y=6)`) | Report 02 §4 (Part 3A) |
| WGSS `7.04%` vs HDS `17.0%` (`2.41×` calibration) | printed in projection header | NB03 **Cell 15 `In[6]`** | Report 03 §3 |

**Figure:** `figures/nb02_fig1_beta_binomial_shrinkage.png`

---

## Cell Map (Quick Reference)

| Notebook | Code cell → `In[n]` → what it prints |
| :--- | :--- |
| **[NB01](../01_nzds_exploratory_data_analysis.ipynb)** | C2 `In[1]` `v2` schema (`61,033` rows, `61` indicators) · **C5 `In[2]` suppression audit (`13,084` `'S'`)** · C7 `In[3]` fig 1 · **C10 `In[4]` top-8 gaps + `15–64` vs `15+` check** · C12 `In[5]` fig 2 · **C15 `In[6]` `5 of 45` count + crude vs age-std** · C17 `In[7]` fig 3 · **C20 `In[8]` full 16-region table + HLFS wages** · C22 `In[9]` fig 4 |
| **[NB02](../02_bayesian_disparity_modelling.ipynb)** | C2 `In[1]` `v2` screening (`53,400` Census rows) · **C5 `In[2]` Empirical-Bayes shrinkage table** · C7 `In[3]` fig 1 · **C10 `In[4]` DiD table + `10 of 16` count** · C12 `In[5]` fig 2 · **C15 `In[6]` RR3 (`+ y=6` check) & wage slope** · C17 `In[7]` fig 3 |
| **[NB03](../03_strategy_deep_dives.ipynb)** | C2 `In[1]` `v2` & projection row counts · **C5 `In[2]` intersectional IC table** · C7 `In[3]` fig 1 · **C10 `In[4]` national + full 16-region housing tables & `r`** · C12 `In[5]` fig 2 · **C15 `In[6]` 20-qtr HQSC + `P05/P50/P95` projections** · C17 `In[7]` fig 3 |
