# Technical Validation & Stakeholder Report — Notebook 01: Exploratory Data Analysis & Suppression Audit

**Source Notebook:** [`01_nzds_exploratory_data_analysis.ipynb`](../01_nzds_exploratory_data_analysis.ipynb)  
**Data Lineage:** `gold/outcomes_mart` (Delta Lake; unifying Whaikaha's `45` official baseline indicators across NZCVS, GSS, HLFS, NZHS, HQSC, YHWS, HES, HILS with extended Stats NZ SDMX API series across `21` geographies)  
**Scope:** Data-quality verification, confidentiality suppression equity audit, cross-domain disparity ranking, mathematical proof of Simpson's age-confounding paradox, regional 2023 Census equity landscape, and 10-year (`2017–2026`) hourly wage dynamics.

---

## Executive Summary

Before fitting statistical models or publishing public dashboards, an official disability monitoring pipeline must establish three foundational truths about its underlying data:
1. **Are missing values random, or is statistical suppression itself inequitable?** `100%` of `13,084` `NULL` outcome values in `gold/outcomes_mart` (`v2`, `61,033` rows) map one-to-one to confidentiality/small-denominator suppression (`suppression == 'S'`). Critically, **every single suppressed cell in the official Whaikaha baseline (`109 / 109`) belongs to the `Disabled` cohort** (`0` in `Non-disabled`), led by **Pacific Peoples (`47` cells)**, while extended Census suppression masks **`45.4%` of MELAA** and **`30.0%` of Pacific peoples** slices versus **`15.0%` of European** slices.
2. **Where are the widest outcome gaps across Government?** Across `43` comparable national percentage indicators, the widest absolute disparities sit in **Employment (`−45.9 pp` at `15+`; `−40.3 pp` at `15–64`)**, **Youth NEET/EET participation (`−36.3 pp`)**, **Adult self-rated good/excellent health (`−27.7 pp` at `15+`; `−31.1 pp` at `15–64`)**, and **School safety (`−27.5 pp`)**.
3. **Can pooled `15+` unstandardised rates be trusted?** **No.** Direct mathematical decomposition on the four Justice/Discrimination indicators that publish both unstandardised and age-standardised series proves **severe Simpson's-paradox attenuation**: raw `15+` crime victimisation hides **`94.4%` of the true disparity** (`+0.58 pp` raw vs. **`+10.37 pp` age-standardised** — a **`17.9×` amplification**).

---

## 1. Lakehouse Schema & Confidentiality Suppression Equity Audit

### A. Mathematical Specification & Worked Validation

Let $\mathcal{D}$ denote `gold/outcomes_mart` (`v2`: `61,033` rows across `61` indicators = `45` baseline + `16` extended). Each row $i \in \mathcal{D}$ carries numeric measure $v_i \in \mathbb{R} \cup \{\text{NULL}\}$ and suppression flag $s_i \in \{\text{''}, \text{NULL}, \text{'S'}\}$.

1. **Exact Bijection Between Missing Values and Suppression:**
   $$\forall i \in \mathcal{D}:\quad (v_i = \text{NULL}) \iff (s_i = \text{'S'})$$
   - Cross-tabulation check (`v2`): `value.notna()` $= 47{,}949$ (`suppression != 'S'`), `value.isna()` $= 13{,}084$ (`suppression == 'S'`: `109` baseline + `12,975` extended Census), off-diagonal mismatches $= \mathbf{0}$.
2. **Silver-Layer RR3 Small-Denominator Suppression Rule (`silver_census_rates.sql`):**
   For multi-category Census numerators summed over RR3-rounded counts, let $Y_g$ be the rounded numerator and $N_g$ the rounded `"Total stated"` denominator. Because Stats NZ RR3 adds $\pm 1$ or $\pm 2$ rounding error independently to numerator and denominator, small denominators ($N_g = 3$ or $6$) can produce impossible rates ($6 / 3 = 200\%$). Our Silver transformation enforces:
   $$v_g = \begin{cases} \text{NULL} \;\; (s_g = \text{'S'}), & Y_g = \text{NULL} \;\lor\; N_g = \text{NULL} \;\lor\; N_g < 20 \\[4pt] \min\!\left(100.0,\; \text{round}\!\left(\frac{100 Y_g}{N_g}, 1\right)\right), & N_g \ge 20 \end{cases}$$
3. **Ethnic Suppression Rate ($R_e$):**
   $$R_e = 100 \times \frac{\sum_{i \in \mathcal{D}_{\text{ext}},\, \text{eth}_i = e} \mathbb{I}(s_i = \text{'S'})}{|\{i \in \mathcal{D}_{\text{ext}} : \text{eth}_i = e\}|}$$
   - **Worked check (`Pacific peoples`):** $\frac{2{,}459}{8{,}186} \times 100 = \mathbf{30.039\% \to 30.0\%}$.
   - **Worked check (`European`):** $\frac{1{,}229}{8{,}186} \times 100 = \mathbf{15.013\% \to 15.0\%}$ (Pacific suppression is **`2.00×` higher** than European).

---

### B. Technical Findings

| Cohort / Ethnicity Slice | Official Whaikaha Baseline `'S'` Cells | Extended Census `'S'` Rows (`v2`) | Total Extended Slice Rows | Extended Suppression Rate $R_e$ (%) |
| :--- | ---: | ---: | ---: | ---: |
| **Disabled (All Ethnicities Combined)** | **109 (`100%` of baseline `'S'`)** | — | — | — |
| **Non-disabled (All Ethnicities Combined)** | **0 (`0%` of baseline `'S'`)** | — | — | — |
| Middle Eastern / Latin American / African (MELAA) | — | 3,714 | 8,186 | **45.4%** |
| Pacific peoples | **47** | 2,459 | 8,186 | **30.0%** |
| Asian | 14 | 2,375 | 8,186 | **29.0%** |
| Māori | 3 | 1,531 | 8,186 | **18.7%** |
| European | 0 | 1,229 | 8,186 | **15.0%** |
| All ethnicities combined | 45 *(sub-age/sex/category)* | 1,667 | 12,650 | **13.2%** |

![Confidentiality Suppression Equity Audit](./figures/nb01_fig1_suppression_equity.png)

---

### C. Plain-English Explainer

Government surveys hide ("suppress") statistics whenever the number of people surveyed in a group is too small to report reliably or safely. Because disabled people are a minority (`~17%` of the population), and disabled Pacific, Asian, or MELAA people in smaller regions are an even smaller group, **privacy and sample-size rules erase nearly half (`45%`) of MELAA regional breakdowns and nearly a third (`30%`) of Pacific regional breakdowns—while erasing zero (`0`) overall non-disabled baseline rows**. Importantly, we must *never* fill these blank cells with averages or zeros; doing so would invent fake official statistics.

### D. Stakeholder "So What?"

- **Commission oversampling in national household surveys:** Whaikaha and Stats NZ should negotiate targeted disability and Pacific/MELAA booster samples in GSS, HLFS, and NZCVS—and restore multi-year pooled tables (`3-year` / `5-year`) where single-year cells are suppressed.
- **Deploy IDI linked administrative Spine indicators:** Full-population administrative registers in the Stats NZ Integrated Data Infrastructure (IDI) eliminate sample-survey suppression for smaller regional and ethnic disability cohorts.

---

## 2. Cross-Domain Baseline Disparity Ranking

### A. Mathematical Specification & Worked Validation

For each baseline percentage indicator $k \in \{1, \dots, 43\}$ at its latest comparable national adult slice (preferring `Age-standardised` where published, `15 years and over` or `15–64 years`, `ethnicity = 'All'`, `gender = 'All'`), we compute the signed and absolute percentage-point disparities:

$$\Delta_k = Y_{k,\text{Dis}} - Y_{k,\text{Non}}, \qquad |\Delta_k| = |Y_{k,\text{Dis}} - Y_{k,\text{Non}}|$$

- **Worked check (Adult Employment `15+`, 2025 HLFS):** $23.4\% - 69.3\% = \mathbf{-45.9\text{ pp}}$ (or on working-age `15–64`: $38.2\% - 78.5\% = \mathbf{-40.3\text{ pp}}$).
- **Worked check (Youth `15–24` in Employment, Education, or Training, 2025 HLFS):** $47.9\% - 84.2\% = \mathbf{-36.3\text{ pp}}$.
- **Worked check (High/Very High Psychological Distress `15+`, 2023/24 NZHS):** $33.0\% - 11.2\% = \mathbf{+21.8\text{ pp}}$ ($2.95\times$ relative risk).

---

### B. Technical Findings — Top 8 Widest National Percentage-Point Disparities

| Outcome Area | Indicator | Period | Disabled (%) | Non-disabled (%) | Disparity $\Delta_k$ (pp) |
| :--- | :--- | :---: | ---: | ---: | ---: |
| **Employment** | Percentage of adults (`15+`) who were employed *(working-age `15–64`: `38.2%` vs `78.5%`, `−40.3 pp`)* | 2025 | 23.4 | 69.3 | **−45.9** |
| **Employment & Education** | Percentage of young people (`15–24`) in employment, education, or training | 2025 | 47.9 | 84.2 | **−36.3** |
| **Health** | Percentage of adults with good, very good, or excellent self-rated health | 2023/24 | 60.1 | 87.8 | **−27.7** |
| **Education** | Percentage of secondary school students who feel safe at school / kura kaupapa Māori | 2025 | 45.7 | 73.2 | **−27.5** |
| **Vision & Principles** | Percentage of adults rating overall life satisfaction highly (`≥7` on `0–10` scale) | 2023/24 | 61.0 | 85.2 | **−24.2** |
| **Health** | Percentage of adults with high or very high psychological distress (past 4 weeks) | 2023/24 | 33.0 | 11.2 | **+21.8** |
| **Education** | Percentage of adults with a school qualification or higher | 2025 | 65.0 | 84.4 | **−19.4** |
| **Employment** | Percentage of adults with enough or more than enough income to meet everyday needs | 2023 | 44.2 | 62.8 | **−18.6** |

![Distribution of Baseline Disparities and Top 12 Dumbbell Chart](./figures/nb01_fig2_baseline_disparities.png)

---

### C. Plain-English Explainer

Across all 43 percentage measures tracked by Whaikaha, disabled New Zealanders do not merely trail by a few percentage points: **the biggest gaps are massive `20` to `45` percentage-point chasms** in economic participation (employment and having enough money for everyday essentials), school safety and youth transitions (`15–24`), and mental/physical wellbeing (1 in 3 disabled adults experiencing high psychological distress vs. 1 in 9 non-disabled adults).

### D. Stakeholder "So What?"

- **Intervene at the `13–24` school-to-work transition:** A `−27.5 pp` school-safety gap in secondary school feeds directly into a `−19.4 pp` qualification gap and a `−36.3 pp` youth EET gap by age `24`, locking in the `−40.3 pp` adult employment gap before age `25`. Ministry of Education and MSD transition programmes (*Enabling Good Lives* youth pathways) offer the highest lifecycle leverage.

---

## 3. Age-Confounding & Simpson's Paradox (`17.9×` Masking Effect)

### A. Mathematical Specification & Worked Validation

Let $a \in \{1, \dots, A\}$ index age strata (`15–25`, `26–64`, `65+`), let $w_{a,d}$ be cohort $d$'s internal age-group weight ($\sum_a w_{a,d} = 1$), and let $w_a^{\text{std}}$ be the standard reference population weight ($\sum_a w_a^{\text{std}} = 1$).
- **Crude (Non-standardised) Disparity:**
  $$\Delta_{\text{crude}} = \sum_{a=1}^A w_{a,\text{Dis}}\, p_{a,\text{Dis}} - \sum_{a=1}^A w_{a,\text{Non}}\, p_{a,\text{Non}}$$
- **Direct Age-Standardised Disparity:**
  $$\Delta_{\text{std}} = \sum_{a=1}^A w_a^{\text{std}}\big(p_{a,\text{Dis}} - p_{a,\text{Non}}\big)$$

Adding and subtracting $\sum_a w_{a,\text{Non}}\, p_{a,\text{Dis}}$ yields the exact **Kitagawa Confounding Decomposition**:

$$\Delta_{\text{crude}} = \underbrace{\sum_{a=1}^A w_{a,\text{Non}}\big(p_{a,\text{Dis}} - p_{a,\text{Non}}\big)}_{\text{True age-specific disparity }(> 0)} + \underbrace{\sum_{a=1}^A \big(w_{a,\text{Dis}} - w_{a,\text{Non}}\big) p_{a,\text{Dis}}}_{\text{Age-composition distortion }(< 0 \text{ when } p_a \downarrow \text{ with age})}$$

Because disability prevalence rises steeply with age ($w_{65+,\text{Dis}} \gg w_{65+,\text{Non}}$) while criminal victimisation falls sharply with age ($p_{65+} \ll p_{15\text{–}25}$), the second term is **strongly negative**, cancelling out almost the entire positive disparity!

#### Step-by-Step Numerical Check — 2024 NZCVS Crime Victimisation (`Any offence`, `15+`)
Exact values from `gold/outcomes_mart`:
- **Non-standardised (`15+`):**
  $$30.0196\% \text{ (Disabled)} - 29.4446\% \text{ (Non-disabled)} = +0.5750\text{ pp} \to \mathbf{+0.58\text{ pp}}$$
  *(Note: raw 95% CIs `[24.81%, 35.23%]` and `[27.99%, 30.90%]` completely overlap—appearing as "zero difference"!)*
- **Age-standardised (`15+`):**
  $$39.6377\% \text{ (Disabled)} - 29.2674\% \text{ (Non-disabled)} = +10.3703\text{ pp} \to \mathbf{+10.37\text{ pp}}$$
- **Amplification Ratio:**
  $$\frac{|\Delta_{\text{std}}|}{|\Delta_{\text{crude}}|} = \frac{10.37}{0.58} = \mathbf{17.88 \to 17.9\times}$$

---

### B. Technical Findings

| NZCVS Indicator (`15+`, National, Latest Wave) | Non-Standardised Gap (pp) | Age-Standardised Gap (pp) | Amplification Ratio $|\Delta_{\text{std}} / \Delta_{\text{crude}}|$ |
| :--- | ---: | ---: | ---: |
| **Experienced $\ge 1$ criminal offence in last 12 months** | **+0.58** | **+10.37** | **17.9×** |
| **Held high trust for the justice system (`4–5` on `1–5` scale)** | −1.81 | **−8.19** | **4.5×** |
| **Treated unfairly by criminal justice system (last 12 months)** | −4.02* | **−12.79*** | **3.2×** |
| **Experienced discrimination in last 12 months** | +11.18 | **+18.04** | **1.6×** |

*\*Published polarity in baseline table; magnitude increases $3.2\times$ under age-standardisation.*

![Simpson's Paradox Age-Standardisation Impact](./figures/nb01_fig3_simpsons_paradox_age_std.png)

---

### C. Plain-English Explainer

Young adults experience far more crime than retirees, while retirees make up a much larger share of the disabled population than the non-disabled population. When you lump everyone aged `15` to `95` into a single unadjusted average, the low crime rate of older disabled retirees drags down the disabled average—making it look as if disabled and non-disabled people face almost identical crime rates (`30.0%` vs `29.4%`, a tiny `+0.58 pp` gap). When you compare disabled and non-disabled people **of the same age**, disabled adults are **`+10.37` percentage points more likely** to be victims of crime (`39.6%` vs `29.3%`)—nearly **18 times larger** than the raw average suggested!

### D. Stakeholder "So What?"

- **Audit the `40` unstandardised baseline indicators:** Only **5 of the 45** official Whaikaha baseline measures currently include age-standardised series. Policy analysts and Ministers must **never dismiss a small raw `15+` gap as "equity achieved"** without checking narrow age bands (`15–29`, `30–64`, `15–64`), and Whaikaha should request age-standardised series from data-custodian agencies for the next Strategy refresh.

---

## 4. Regional Equity Landscape & 10-Year Hourly Wage Trajectory

### A. Mathematical Specification & Worked Validation

1. **Regional Disparity Matrix (`2023 Census` across $R = 16$ Regional Councils):**
   $$\Delta_{r,m} = Y_{r,m,\text{Dis}} - Y_{r,m,\text{Non}}$$
2. **HLFS Absolute & Relative Hourly Wage Gap (`2017–2026`, Working-Age `15–64`, `INC_INC_016`):**
   $$\Delta^{\$}_t = W_{t,\text{Dis}} - W_{t,\text{Non}}, \qquad \Delta^{\%}_t = 100 \times \left(\frac{W_{t,\text{Dis}}}{W_{t,\text{Non}}} - 1\right)$$
   - **Worked check (`2022` peak inflation shock):** $\$25.24 - \$29.73 = \mathbf{-\$4.49/\text{hr}}$; relative gap $= 100 \times \left(\frac{25.24}{29.73} - 1\right) = \mathbf{-15.10\%}$.
   - **Worked check (`2026` latest June quarter):** $\$33.31 - \$35.96 = \mathbf{-\$2.65/\text{hr}}$; relative gap $= 100 \times \left(\frac{33.31}{35.96} - 1\right) = \mathbf{-7.37\% \to -7.4\%}$.

---

### B. Technical Findings

#### Summary Distribution Across All 16 Regional Councils (2023 Census Gaps, pp)

| Statistic | Employed (`15+`, pp) | Bachelor's Degree+ (`15+`, pp) | Damp Dwelling (`All ages`, pp) |
| :--- | ---: | ---: | ---: |
| **Mean across 16 regions** | −34.6 | −13.5 | +6.9 |
| **Standard Deviation** | 2.1 | 3.3 | 1.8 |
| **Smallest gap** | −29.0 *(Gisborne)* | −8.5 *(West Coast)* | +3.8 *(Marlborough)* |
| **Median (`50th` percentile)** | −34.7 | −12.8 | +6.6 |
| **Widest gap** | −37.4 *(Marlborough)* | −20.3 *(Wellington; Auckland −20.0)* | **+10.4 *(Auckland & West Coast)*** |

#### HLFS Working-Age (`15–64`) Median Hourly Earnings (`2017–2026`, \$ NZD)

| Year | Disabled (\$/hr) | Non-disabled (\$/hr) | Dollar Gap $\Delta^{\$}_t$ (\$/hr) | Relative Gap $\Delta^{\%}_t$ (%) |
| :---: | ---: | ---: | ---: | ---: |
| 2017 | 21.50 | 24.51 | −3.01 | −12.3% |
| 2018 | 23.02 | 25.00 | −1.98 | −7.9% |
| 2019 | 24.00 | 25.57 | −1.57 | −6.1% |
| 2020 | 25.00 | 27.00 | −2.00 | −7.4% |
| 2021 | 25.22 | 27.81 | −2.59 | −9.3% |
| **2022** | **25.24** | **29.73** | **−4.49** | **−15.1%** |
| 2023 | 28.00 | 31.83 | −3.83 | −12.0% |
| 2024 | 31.00 | 33.56 | −2.56 | −7.6% |
| 2025 | 32.00 | 35.00 | −3.00 | −8.6% |
| **2026** | **33.31** | **35.96** | **−2.65** | **−7.4%** |

![2023 Regional Disparity Heatmap and 2017-2026 Hourly Earnings](./figures/nb01_fig4_regional_heatmap_and_wages.png)

---

### C. Plain-English Explainer

No region in New Zealand is free of disability inequity: in every single region, disabled adults have substantially lower employment and university-degree rates, and disabled households are more likely to live in damp homes—peaking at a **`+10.4` percentage-point dampness gap in both Auckland and the West Coast**. Meanwhile, even among disabled working-age adults who *do* secure paid jobs, median pay sits **`\$2.65/hr` (`7.4%`) below** non-disabled peers in 2026 (`\$5,512/year` less on a 40-hour week), after spiking to **`−\$4.49/hr` (`−15.1%`)** when disabled wages stagnated between 2021 (`\$25.22`) and 2022 (`\$25.24`).

### D. Stakeholder "So What?"

- **Look beyond employment headcounts to job quality and pay:** Closing the employment rate gap is necessary, but employed disabled New Zealanders also face persistent hourly wage penalties and `2021–2022`-style inflation vulnerability. Public-sector pay-gap reporting (Kia Toipoto) should include disability pay gaps alongside gender and ethnic pay gaps.
- **Regional commissioning requires local context:** Identical headline gaps (`+10.4 pp` dampness in Auckland and West Coast) stem from completely different local housing markets, motivating the Bayesian regional uncertainty models in Notebook 02 and the tenure attribution analysis in Notebook 03.
