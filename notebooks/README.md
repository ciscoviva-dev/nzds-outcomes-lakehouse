# NZDS Outcomes — Exploratory, Bayesian & Strategic Deep-Dive Notebooks

Executed Jupyter notebooks reading directly from the standalone **Delta Lakehouse** (`dashboard/pipeline/lakehouse/gold/`):

1. **[01_nzds_exploratory_data_analysis.ipynb](./01_nzds_exploratory_data_analysis.ipynb)**
   - Schema verification and **confidentiality suppression equity audit**.
   - Cross-domain baseline disparity distributions and top-12 widest gaps.
   - **Age-confounding & Simpson's paradox** (`+0.58 pp` unstandardised vs. `+10.37 pp` age-standardised crime victimisation gap — `18×` masking).
   - 2023 Census regional disparity heatmap across 16 Regional Councils and 2017–2026 HLFS hourly earnings trajectory.

2. **[02_bayesian_disparity_modelling.ipynb](./02_bayesian_disparity_modelling.ipynb)**
   - **Hierarchical Beta-Binomial Partial Pooling (Empirical Bayes)**: Shrinks small-region noise (`n = 33–60`) on 2023 Pacific disabled adult employment (`Nelson −11.5 pp`, `Marlborough −10.3 pp`) and computes 95% HDIs + $P(\text{Gap}_r < \text{Gap}_{\text{NZ}})$.
   - **Posterior Difference-in-Disparities (`2018 → 2023` Damp Housing)**: Quantifies the `+1.86 pp` national widening (`P = 1.0000`) and regional posterior probabilities across all 16 Regional Councils.
   - **Stats NZ RR3 Measurement-Error Likelihood & Conjugate Student-$t$ Trend Regression**: Incorporates exact base-3 random rounding probabilities on small regional NZSL counts and estimates the 2017–2026 hourly wage-gap trend slope (`P(widening) = 83.1%`).

3. **[03_strategy_deep_dives.ipynb](./03_strategy_deep_dives.ipynb)**
   - **Wai 2575 (*Hauwhaikaha*) & *‘Atoatoali’o* Intersectionality**: Bayesian additive interaction contrasts showing super-additive compounding on severe housing deprivation (`6.6%` tāngata whaikaha Māori, `10.0%` Pacific disabled — `9.1×` European non-disabled) and unmasking the `30–64` prime-age employment reversal.
   - **Housing Mechanism Attribution (`2018 → 2023`)**: Tracks the `−2.6 pp` fall in Kāinga Ora share and `+3.6 pp` shift into private rentals among disabled renters alongside regional rental-vs-dampness patterns (`r = +0.47`).
   - **Pre-PPNHI Health Baseline & Stochastic `2024–2053` Demand Fan Charts**: Analyses 20 consecutive quarters (`2020 Q3 – 2025 Q2`) of HQSC clinical involvement gaps and `POPPR_NAT_007` `P05/P50/P95` projections showing `85+` disabled headcounts nearly tripling (`+173.9%`) by 2051.

## Technical Validation & Stakeholder Reports

Companion technical reports with full $\LaTeX$ mathematical derivations, step-by-step hand-verifiable numerical checks, plain-English explainers, and stakeholder *"So What?"* recommendations:

- **[Live Excel Calculations Workbook (`nzds_calculations_validation.xlsx`)](./reports/nzds_calculations_validation.xlsx)** *(7-tab formula-driven Excel workbook recreating every calculation across all 3 notebooks & reports with live cross-references)*
- **[Report 00 — Biggest Issues Validation Guide](./reports/00_biggest_issues_validation_guide.md)** *(maps each headline issue → notebook cell `In[n]` → report section → figure, with evidence-strength caveats)*
- **[Report 01 — Exploratory Data Analysis, Suppression Audit & Simpson's Paradox](./reports/01_eda_technical_report.md)**
- **[Report 02 — Bayesian Hierarchical Shrinkage, DiD Posteriors & RR3 Uncertainty](./reports/02_bayesian_modelling_technical_report.md)**
- **[Report 03 — NZDS Strategy Deep-Dives: Wai 2575, Housing Mechanism, PPNHI & 2051 Demand](./reports/03_strategy_deep_dives_technical_report.md)**

## Running & Rebuilding Locally

All three notebooks are generated and executed deterministically (`seed = 2026`) against `gold/outcomes_mart` (`v2`) and `gold/disability_demand_projections` (`v0`) via the versioned scripts in [`./build/`](./build/):

```bash
cd notebooks
# Rebuild all 3 notebooks, Excel workbook, HTML & PDFs, and verify 0 errors:
python build/run_all.py

# Or open interactively:
jupyter lab
```
