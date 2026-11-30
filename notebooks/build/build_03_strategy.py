"""Build and execute 03_strategy_deep_dives.ipynb against gold/outcomes_mart (v2) and gold/disability_demand_projections."""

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
OUT_NB = NOTEBOOKS_DIR / "03_strategy_deep_dives.ipynb"

cells = [
    new_markdown_cell(
        """# NZ Disability Strategy (2026–2030) Deep-Dives: Wai 2575 Intersectionality, Housing Attribution, PPNHI Baseline & 2051 Demand Forecasts

**Objective:** Address four core policy-analytic priorities identified in the **New Zealand Disability Strategy 2026–2030**, the **Waitangi Tribunal Wai 2575 (*Hauwhaikaha*) Report**, and Whaikaha's **Health Change Story**:

1. **Wai 2575 & *‘Atoatoali’o* Intersectionality Decomposition:** Do tāngata whaikaha Māori and Pacific disabled people experience *additive* or *super-additive (compounding)* barriers in severe housing deprivation, rented tenure, qualifications, and prime-age (`30–64`) employment?
2. **Housing Mechanism Attribution (`2018 → 2023`):** How did shifts between owner-occupation, Kāinga Ora social housing, and private landlords co-move with the `+1.86 pp` widening of the disability damp-housing gap?
3. **Health System Pre-PPNHI Baseline (`2020 Q3 – 2025 Q2`):** Across 20 consecutive quarters of HQSC Patient Experience surveys (`8` quarters for outpatient), have shared decision-making gaps narrowed in primary care vs. hospitals ahead of Health NZ's **Patient Profile & National Health Index (PPNHI)** rollout (*Health Actions 4–5*)?
4. **Stochastic Ageing & Regional Demand Projections (`2024–2053`):** Combining 2023 Census 5-year age disability rates with Stats NZ's `P05 / P50 / P95` stochastic projections (`POPPR_NAT_007` & `POPPR_SUB_014`), where and how fast will disability support and accessible infrastructure demand grow through 2030, 2040, and 2051?"""
    ),
    new_markdown_cell("## 1. Load Gold Lakehouse Tables & Screen Missing / Suppressed Values"),
    new_code_cell(
        """import sys
from pathlib import Path
import numpy as np
import pandas as pd
from scipy import stats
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
proj = lake.open("gold", "disability_demand_projections").to_pandas()

print(f"gold/outcomes_mart (v{lake.open('gold', 'outcomes_mart').version()}): {len(df):,} rows, {df['indicator'].nunique()} indicators")
print(f"  Populated value rows : {df['value'].notna().sum():,}")
print(f"  Suppressed ('S') rows: {(df['suppression'] == 'S').sum():,} (exact match with NULL values: {int(df['value'].isna().sum()) == int((df['suppression'] == 'S').sum())})")
print(f"\\ngold/disability_demand_projections (v{lake.open('gold', 'disability_demand_projections').version()}): {len(proj):,} rows")
print(f"  Any NULLs in projection mart: {int(proj.isna().sum().sum())}")"""
    ),
    new_markdown_cell(
        """**Schema & Missing-Value Verification:**
* `gold/outcomes_mart` (`v2`) holds **61,033 rows across 61 indicators** (`45` official Whaikaha baseline + `16` extended Stats NZ API series), with **47,949 populated rows** and **13,084 suppressed (`'S'`) rows** (`100%` of `NULL` values are accounted for by confidentiality/RR3 small-denominator suppression—none are dropped columns or unlabelled missingness, and none are imputed).
* `gold/disability_demand_projections` (`v0`) holds **2,235 rows with 0 NULLs**, covering National annual stochastic scenarios (`P05`, `P50`, `P95`, `2024–2053`) and Regional Council 5-yearly scenarios (`LOW`, `MEDIUM`, `HIGH`, `2023–2053`)."""
    ),
    new_markdown_cell(
        """## 2. Wai 2575 & *‘Atoatoali’o* Intersectionality: Additive vs. Compounding Penalty

To test whether ethnic and disability inequities compound beyond simple addition, let $p_{00}$ denote **European Non-disabled** (reference), $p_{01}$ **European Disabled**, $p_{10}$ **Māori (or Pacific) Non-disabled**, and $p_{11}$ **Tāngata Whaikaha Māori (or Pacific Disabled)**. Under an additive risk-difference baseline, the expected dual-marginalised rate is $p_{00} + (p_{01} - p_{00}) + (p_{10} - p_{00})$. The **Bayesian Interaction Contrast (Excess Compounding Penalty)** is:

$$\\text{IC} = p_{11} - p_{10} - p_{01} + p_{00}$$

Using exact `Beta(1 + y, 1 + n - y)` posteriors on 2023 Census counts, we evaluate both the total disparity ($p_{11} - p_{00}$) and $\\text{IC}$ with 95% Highest Density Credible Intervals—and show why **matching prime working age (`30–64 years`)** is essential to avoid age-structure distortion in employment."""
    ),
    new_code_cell(
        """def hdi_95(samples: np.ndarray) -> tuple[float, float]:
    s = np.sort(samples)
    m = int(np.floor(0.95 * len(s)))
    i = int(np.argmin(s[m:] - s[:len(s) - m]))
    return float(s[i]), float(s[i + m])

specs_inter = [
    ("Severe housing deprivation (All ages)", "Percentage of people experiencing severe housing deprivation (homelessness)", "All ages"),
    ("Living in rented dwelling (All ages)", "Percentage of people living in non-owner-occupied (rented) dwellings (Census regional)", "All ages"),
    ("Employed — Raw 15+ (Age-confounded!)", "Percentage of adults employed (Census regional)", "15 years and over"),
    ("Employed — Prime working age (30–64)", "Percentage of adults employed (Census regional)", "30-64 years"),
    ("Bachelor's degree+ (30–64)", "Percentage of adults with a bachelor's degree or higher (Census regional)", "30-64 years"),
]

inter_records = []
for short_lbl, ind_name, age_band in specs_inter:
    sub = df[
        (df["indicator"] == ind_name)
        & (df["date"] == "2023")
        & (df["geography"] == "New Zealand")
        & (df["age"] == age_band)
        & (df["gender"] == "All")
        & (df["ethnicity"].isin(["European", "Māori", "Pacific peoples"]))
    ].set_index(["ethnicity", "disability_status"])

    def draw_p(eth: str, dis: str) -> np.ndarray:
        r = sub.loc[(eth, dis)]
        y, n = float(r["numerator_count"]), float(r["denominator_count"])
        return 100.0 * rng.beta(1.0 + y, 1.0 + n - y, size=50_000)

    p00 = draw_p("European", "Non-disabled")
    p01 = draw_p("European", "Disabled")
    for eth_label in ("Māori", "Pacific peoples"):
        p10 = draw_p(eth_label, "Non-disabled")
        p11 = draw_p(eth_label, "Disabled")
        total_gap = p11 - p00
        ic = p11 - p10 - p01 + p00
        ic_lo, ic_hi = hdi_95(ic)
        inter_records.append({
            "Outcome": short_lbl,
            "Cohort": "Tāngata Whaikaha Māori" if eth_label == "Māori" else "Pacific Disabled",
            "Euro_NonDis_%": round(float(p00.mean()), 1),
            "Euro_Dis_%": round(float(p01.mean()), 1),
            "Eth_NonDis_%": round(float(p10.mean()), 1),
            "Dual_Cohort_%": round(float(p11.mean()), 1),
            "Total_Gap_vs_Ref_pp": round(float(total_gap.mean()), 1),
            "Interaction_IC_pp": round(float(ic.mean()), 2),
            "IC_95_HDI": f"[{ic_lo:+.2f}, {ic_hi:+.2f}]",
        })

inter_df = pd.DataFrame(inter_records)
print(inter_df.to_string(index=False))"""
    ),
    new_markdown_cell(
        """**Wai 2575 & *‘Atoatoali’o* Intersectionality Findings:**
1. **Super-Additive Compounding in Severe Housing Deprivation (Homelessness):**
   * Relative to European non-disabled New Zealanders (`1.1%`), **Tāngata Whaikaha Māori experience `6.6%` severe housing deprivation (`6.0×` higher; `+5.5 pp`)** with a statistically decisive **super-additive interaction penalty of `+0.88 pp` (`95% HDI [+0.65, +1.10]`)**.
   * **Pacific disabled people reach `10.0%` (`1 in 10`; `9.1×` higher; `+8.9 pp`)**, with an even larger **super-additive compounding penalty of `+1.48 pp` (`95% HDI [+1.09, +1.88]`)**.
2. **Rented-Tenure Concentration:** **55.9% of tāngata whaikaha Māori (`+30.5 pp` vs. ref; super-additive `IC = +1.78 pp`)** and **66.9% of Pacific disabled people (`+41.6 pp` vs. ref; sub-additive `IC = −3.17 pp` because non-disabled Pacific renting is already `62.3%`)** live in non-owner-occupied dwellings.
3. **Unmasking Prime-Age (`30–64`) Employment:** On raw `15+` employment, European disabled adults appear lower (`32.7%`) than tāngata whaikaha Māori (`38.6%`) solely because a much larger share of European disabled people are aged `65+` (retired). Once matched on prime working age (**`30–64 years`**), **Tāngata Whaikaha Māori drop to `45.3%` (`−40.0 pp` below European non-disabled `85.2%`)** and **Pacific disabled adults reach only `47.1%` (`−38.2 pp`)**, both worse than European disabled `30–64` adults (`53.3%`, `−31.9 pp`). *(Note: on `Bachelor's degree+`, positive linear `IC` reflects floor compression near `0%`; on a relative scale Pacific disabled attainment `10.4%` is `0.30×` the `35.2%` reference rate.)*"""
    ),
    new_code_cell(
        """fig, axes = plt.subplots(1, 2, figsize=(14.0, 5.2))

# Left: Severe Housing Deprivation (%) across the 4 intersectional groups
homeless_sub = df[
    (df["indicator"] == "Percentage of people experiencing severe housing deprivation (homelessness)")
    & (df["date"] == "2023") & (df["geography"] == "New Zealand")
    & (df["age"] == "All ages") & (df["gender"] == "All")
    & (df["ethnicity"].isin(["European", "Māori", "Pacific peoples"]))
].pivot(index="ethnicity", columns="disability_status", values="value").loc[["European", "Māori", "Pacific peoples"]]

x = np.arange(len(homeless_sub))
w = 0.35
b_non = axes[0].bar(x - w / 2, homeless_sub["Non-disabled"], width=w, color="#568c9a", label="Non-disabled")
b_dis = axes[0].bar(x + w / 2, homeless_sub["Disabled"], width=w, color="#9d2020", label="Disabled")
axes[0].set_xticks(x)
axes[0].set_xticklabels(["European", "Māori", "Pacific peoples"], fontsize=10)
axes[0].set_ylabel("Severe Housing Deprivation Rate (%)")
axes[0].set_title("2023 Severe Housing Deprivation: Super-Additive Risk", fontsize=11, fontweight="bold", color="#2c1e47")
axes[0].set_ylim(0, 11.8)
axes[0].legend(frameon=True)
for bars in (b_non, b_dis):
    for bar in bars:
        v = bar.get_height()
        axes[0].text(bar.get_x() + bar.get_width() / 2, v + 0.25, f"{v:.1f}%", ha="center", fontsize=9, fontweight="bold")

# Right: Prime-age (30-64) vs Raw (15+) Employment showing Simpson's age-structure trap
emp_compare = df[
    (df["indicator"] == "Percentage of adults employed (Census regional)")
    & (df["date"] == "2023") & (df["geography"] == "New Zealand")
    & (df["age"].isin(["15 years and over", "30-64 years"]))
    & (df["gender"] == "All") & (df["disability_status"] == "Disabled")
    & (df["ethnicity"].isin(["European", "Māori", "Pacific peoples"]))
].pivot(index="ethnicity", columns="age", values="value").loc[["European", "Māori", "Pacific peoples"]]

b_15 = axes[1].bar(x - w / 2, emp_compare["15 years and over"], width=w, color="#9ca3af", label="Raw 15+ Disabled (Age-confounded)")
b_30 = axes[1].bar(x + w / 2, emp_compare["30-64 years"], width=w, color="#1f5f6b", label="Prime Working Age 30–64 Disabled")
axes[1].set_xticks(x)
axes[1].set_xticklabels(["European Disabled", "Tāngata Whaikaha Māori", "Pacific Disabled"], fontsize=9.5)
axes[1].set_ylabel("Employment Rate (%)")
axes[1].set_title("Why Age-Matching Matters: 15+ vs 30–64 Disabled Employment", fontsize=11, fontweight="bold", color="#2c1e47")
axes[1].set_ylim(0, 64)
axes[1].legend(frameon=True)
for bars in (b_15, b_30):
    for bar in bars:
        v = bar.get_height()
        axes[1].text(bar.get_x() + bar.get_width() / 2, v + 1.0, f"{v:.1f}%", ha="center", fontsize=9, fontweight="bold")

plt.tight_layout()
plt.show()"""
    ),
    new_markdown_cell(
        """**Visual Insight — Compounding Vulnerability & Age-Band Reversal:**
The left panel illustrates how severe housing deprivation escalates multiplicatively across ethnicity and disability (`1.1%` European non-disabled → `6.6%` tāngata whaikaha Māori → `10.0%` Pacific disabled). The right panel exposes a critical analytical trap for Wai 2575 monitoring: on pooled `15+` data (grey bars), tāngata whaikaha Māori appear *more* employed (`38.6%`) than European disabled adults (`32.7%`), but within prime working age `30–64` (teal bars) the ranking **reverses completely** (`45.3%` Māori and `47.1%` Pacific vs. `53.3%` European disabled)."""
    ),
    new_markdown_cell("## 3. Housing Mechanism Attribution (`2018 → 2023`): Tenure & Landlord Shift"),
    new_code_cell(
        """# Compare 2018 -> 2023 Tenure & Landlord composition nationally and across 16 Regions
housing_inds = {
    "Percentage of people living in non-owner-occupied (rented) dwellings (Census regional)": "Renting (%)",
    "Percentage of renters renting from a private landlord, trust, or business (Census regional)": "Private landlord (% of renters)",
    "Percentage of renters living in Kāinga Ora public housing (Census regional)": "Kāinga Ora (% of renters)",
    "Percentage of people living in damp dwellings (Census regional)": "Damp dwelling (%)",
}

nat_h = (
    df[
        df["indicator"].isin(housing_inds.keys())
        & (df["geography"] == "New Zealand")
        & (df["age"] == "All ages")
        & (df["ethnicity"] == "All")
        & (df["gender"] == "All")
    ]
    .assign(metric=lambda d: d["indicator"].map(housing_inds))
    .pivot_table(index=["metric", "date"], columns="disability_status", values="value")
    .assign(gap_pp=lambda x: (x["Disabled"] - x["Non-disabled"]).round(1))
)
print("National Housing Tenure, Landlord Sector & Dampness (2018 vs 2023):")
print(nat_h.to_string())

# Regional cross-section (2023, 16 Regional Councils): Disabled Renting + Private/KO mix vs Dampness
reg_h = (
    df[
        df["indicator"].isin(housing_inds.keys())
        & (df["date"] == "2023")
        & (df["age"] == "All ages")
        & (df["ethnicity"] == "All")
        & (df["gender"] == "All")
        & (df["disability_status"] == "Disabled")
        & (~df["geography"].str.contains("Health Region"))
        & (df["geography"] != "New Zealand")
    ]
    .assign(metric=lambda d: d["indicator"].map(housing_inds))
    .pivot(index="geography", columns="metric", values="value")
    .dropna()
)
r_val, p_val = stats.pearsonr(reg_h["Renting (%)"], reg_h["Damp dwelling (%)"])
print(f"\\nAcross 16 Regions (2023 Disabled cohort): Corr(Renting %, Damp dwelling %) = {r_val:+.3f} (two-sided p = {p_val:.3f})")
print("\\n2023 Regional Disabled Housing Profile (sorted by Damp dwelling %):")
print(reg_h[["Damp dwelling (%)", "Renting (%)", "Private landlord (% of renters)", "Kāinga Ora (% of renters)"]].sort_values("Damp dwelling (%)", ascending=False).to_string())"""
    ),
    new_markdown_cell(
        """**Housing Mechanism Findings & Analytical Caveats:**
Between 2018 and 2023, two structural housing shifts co-moved with the widening damp-housing gap:
1. **Widening Tenure Gap (`+6.3 pp → +7.1 pp`):** Non-disabled renting declined (`32.6% → 31.9%`) while disabled renting edged up (`38.9% → 39.0%`).
2. **Shift Out of Kāinga Ora Into Private Rentals (`+3.6 pp`):** Among disabled renters, the proportion housed by **Kāinga Ora fell from `23.5%` to `20.9%` (`−2.6 pp`)**, while the proportion renting from **private landlords rose from `69.4%` to `73.0%` (`+3.6 pp`)** (whereas non-disabled private-rental share remained unchanged at `87.2% → 87.3%`). Across the 16 regions, higher disabled rental prevalence aligns positively with damp-dwelling exposure (`r = +0.473`, two-sided `p = 0.064`), with rural deprivation hotspots (**Gisborne `40.4%` damp**, **Northland `33.1%`**, **West Coast `30.4%`**) suffering severe dampness even at moderate rental shares.
* **Methodological caveat (ecological & descriptive scope):** Because published Census tables do not cross-tabulate `disability × tenure × dampness` at unit-record level, this shift documents **descriptive macro co-movement** rather than individual-level causal mediation, and the 16-region ecological correlation (`p = 0.064`) is suggestive rather than statistically significant at the `5%` level. Confirming individual-level mediation requires linked Census dwelling records in the Stats NZ IDI."""
    ),
    new_code_cell(
        """fig, axes = plt.subplots(1, 2, figsize=(13.8, 5.0))

# Left: 2018 vs 2023 Landlord Sector shift among Disabled Renters
metrics_shift = ["Kāinga Ora (% of renters)", "Private landlord (% of renters)"]
d18 = [nat_h.loc[(m, "2018"), "Disabled"] for m in metrics_shift]
d23 = [nat_h.loc[(m, "2023"), "Disabled"] for m in metrics_shift]
x_m = np.arange(len(metrics_shift))
w = 0.34
b18 = axes[0].bar(x_m - w / 2, d18, width=w, color="#568c9a", label="2018 Census (Disabled renters)")
b23 = axes[0].bar(x_m + w / 2, d23, width=w, color="#1f5f6b", label="2023 Census (Disabled renters)")
axes[0].set_xticks(x_m)
axes[0].set_xticklabels(["Kāinga Ora Public Housing", "Private Landlord / Trust"], fontsize=10)
axes[0].set_ylabel("Share of Disabled Renters (%)")
axes[0].set_title("Disabled Renters Shifted Toward Private Landlords (2018→2023)", fontsize=10.8, fontweight="bold", color="#2c1e47")
axes[0].set_ylim(0, 84)
axes[0].legend(frameon=True)
for bars in (b18, b23):
    for bar in bars:
        v = bar.get_height()
        axes[0].text(bar.get_x() + bar.get_width() / 2, v + 1.2, f"{v:.1f}%", ha="center", fontsize=9, fontweight="bold")

# Right: Scatter + regression band of Regional Disabled Renting (%) vs Damp Dwelling (%)
sns.regplot(
    data=reg_h, x="Renting (%)", y="Damp dwelling (%)",
    scatter_kws={"s": 60, "color": "#493276"},
    line_kws={"color": "#9d2020", "linewidth": 2},
    ax=axes[1]
)
for geo_name, row_v in reg_h.iterrows():
    if row_v["Damp dwelling (%)"] >= 29.5 or row_v["Renting (%)"] >= 40 or row_v["Damp dwelling (%)"] <= 16.5:
        short_g = geo_name.replace(" Region", "")
        axes[1].text(row_v["Renting (%)"] + 0.35, row_v["Damp dwelling (%)"] + 0.35, short_g, fontsize=8.3)
axes[1].set_title(f"2023 Regional Disabled Renting vs Dampness (r = {r_val:+.2f}, p = {p_val:.2f})", fontsize=10.8, fontweight="bold", color="#2c1e47")
axes[1].set_xlabel("Disabled People in Rented Dwellings (%)")
axes[1].set_ylabel("Disabled People in Damp Dwellings (%)")
axes[1].set_xlim(23.5, 51.5)

plt.tight_layout()
plt.show()"""
    ),
    new_markdown_cell(
        """**Visual Insight — Dual Urban-Rental & Rural-Stock Housing Pressures:**
The regional scatter plot (right) separates two distinct housing policy regimes for NZDS Housing actions:
1. **High-rent urban markets (`Auckland 47.7% renting, 31.3% damp`; `Wellington 40.5% renting, 29.8% damp`)** where affordability concentrates disabled households in private rentals.
2. **Older rural/provincial stock (`Gisborne 40.4% damp`; `Northland 33.1% damp`; `West Coast 30.4% damp`)** where dampness sits well above the regression line even among owner-occupied and whānau dwellings, requiring targeted home-remediation/insulation grants alongside Kāinga Ora supply."""
    ),
    new_markdown_cell("## 4. Pre-PPNHI Health Baseline (`2020–2025`) & Stochastic Ageing Demand (`2024–2053`)"),
    new_code_cell(
        """# Part A: 20-Quarter HQSC Patient Experience Shared Decision-Making Gaps (2020 Q3 - 2025 Q2; Quarter series only)
hqsc_map = {
    "Percentage of adults who said the health care professional at their most recent appointment involved them as much as they wanted in making decisions about their treatment and care": "Primary Care (GP)",
    "Percentage of adults who said they were involved as much as they wanted to be in making decisions about their treatment and care during their most recent hospital inpatient stay": "Hospital Inpatient",
    "Percentage of adults who said the health care professional at their most recent hospital outpatient appointment involved them as much as they wanted in making decisions about their treatment and care": "Hospital Outpatient",
}

hqsc_sub = df[
    df["indicator"].isin(hqsc_map.keys())
    & (df["collection_period"] == "Quarter")
    & (df["age"] == "15 years and over")
    & (df["ethnicity"] == "All")
    & (df["gender"] == "All")
    & df["value"].notna()
].copy()
hqsc_sub["setting"] = hqsc_sub["indicator"].map(hqsc_map)
hqsc_piv = (
    hqsc_sub.pivot_table(index=["setting", "date"], columns="disability_status", values="value")
    .dropna()
    .assign(gap_pp=lambda x: (x["Disabled"] - x["Non-disabled"]).round(2))
    .reset_index()
)
# Sort chronologically by (year, quarter)
hqsc_piv["sort_key"] = hqsc_piv["date"].apply(lambda s: int(s[:4]) * 10 + int(s[-1]))
hqsc_piv = hqsc_piv.sort_values(["setting", "sort_key"])

print("HQSC Shared Decision-Making Disparity Summary (Disabled - Non-disabled, pp, Quarter series):")
print(hqsc_piv.groupby("setting")["gap_pp"].agg(quarters="count", mean_gap="mean", min_gap="min", max_gap="max", latest_2025Q2="last").round(2).to_string())

# Part B: Stochastic National Projections (POPPR_NAT_007: P05, P50, P95, 2024-2053)
nat_proj = proj.query("flow_id == 'POPPR_NAT_007'").copy()
nat_proj["year_int"] = nat_proj["year"].astype(int)

# Also compute HDS-calibrated national headcount ONLY for All ages (5+) (applying a flat 2.415x scalar to 85+ would imply 85.1% disabled, which is age-inconsistent)
hds_scale = 17.0 / float(nat_proj.query("year == '2025' and scenario == 'P50' and life_stage == 'All ages (5+)'")["implied_disabled_share_pct"].iloc[0])
fan_bounds = (
    nat_proj.query("year in ['2025', '2030', '2040', '2051'] and life_stage in ['All ages (5+)', '65-84 years', '85 years and over']")
    .pivot_table(index=["life_stage", "year"], columns="scenario", values="projected_disabled_pop")
    .reset_index()
)
p50_share = nat_proj.query("scenario == 'P50' and year in ['2025', '2030', '2040', '2051']")[["life_stage", "year", "implied_disabled_share_pct"]]
milestones = fan_bounds.merge(p50_share, on=["life_stage", "year"]).sort_values(["life_stage", "year"])
milestones["hds_calibrated_P50"] = np.where(
    milestones["life_stage"] == "All ages (5+)",
    (milestones["P50"] * hds_scale).round(0).astype(int).astype(str),
    "N/A (all-ages only)",
)
print(f"\\nNational Disability Projections (Census WGSS P05/P50/P95 + All-ages HDS {hds_scale:.2f}x calibrated P50):")
print(milestones[["life_stage", "year", "P05", "P50", "P95", "hds_calibrated_P50", "implied_disabled_share_pct"]].to_string(index=False))"""
    ),
    new_markdown_cell(
        """**Pre-PPNHI Health Baseline & Ageing Demand Findings (with Modelling Caveats):**
* **Persistent Clinical Involvement Gaps (`2020 Q3 – 2025 Q2`):** Filtering strictly to `Quarter` survey waves (excluding pooled annual rollups), disabled adults consistently report lower involvement in treatment decisions across **Hospital Inpatient stays (`20` quarters, `mean −12.70 pp`; `−9.6 pp` in `2025 Q2`)**, **Primary Care GP visits (`20` quarters, `mean −6.09 pp`; `−5.4 pp` in `2025 Q2`)**, and **Hospital Outpatient clinics (`8` quarters since `2023 Q3`, `mean −5.81 pp`; `−6.9 pp` in `2025 Q2`)**. This establishes a pre-intervention baseline for **Health Actions 1, 2, and 5 (PPNHI)** *(note: quarterly survey series confirm the persistent gap; attributing that gap specifically to missing NHI accessibility flags is the policy mechanism PPNHI will test prospectively)*.
* **Demographic Demand Surge (`2025 → 2051`):** Driven by rapid ageing, the **Census WGSS high-need disabled population** grows from **`352,144` (`2025`) → `384,284` (`2030`) → `500,411` (`2051`, `P05–P95 [464,518, 537,144]`, `+42.1%`)**—corresponding to **`~850,348` (`2025`) → `~927,959` (`2030`) → `~1,208,379` (`2051`)** under the broader **HDS (`17%`) all-ages scalar calibration** *(restricted strictly to `All ages (5+)`, because applying a flat `2.415×` scalar to `85+` where WGSS prevalence is already `35.25%` would imply an age-inconsistent `85.1%` prevalence)*. Critically, the **`85+` Census-WGSS disabled cohort nearly triples (`+173.9%`)** from `22,980` (`2025`) to `62,949` (`2051`). *(Modelling note: projections hold 2023 age-specific disability rates constant to isolate pure demographic ageing, and the `P05–P95` fan captures Stats NZ demographic uncertainty rather than future morbidity compression/expansion.)*"""
    ),
    new_code_cell(
        """fig, axes = plt.subplots(1, 2, figsize=(14.4, 5.2))

# Left: Continuous quarterly line chart of HQSC Shared Decision-Making Gaps (2020 Q3 - 2025 Q2)
all_qtrs = sorted(hqsc_piv["date"].unique(), key=lambda s: (int(s[:4]), int(s[-1])))
q_idx_map = {q: i for i, q in enumerate(all_qtrs)}
palette_h = {"Primary Care (GP)": "#1f5f6b", "Hospital Inpatient": "#9d2020", "Hospital Outpatient": "#d97706"}

axes[0].axhline(0, color="#374151", linestyle="--", linewidth=1)
for setting, g in hqsc_piv.groupby("setting"):
    xs = [q_idx_map[d] for d in g["date"]]
    axes[0].plot(xs, g["gap_pp"], marker="o", markersize=4.5, linewidth=2.0, color=palette_h[setting], label=setting)

tick_positions = list(range(0, len(all_qtrs), 4)) + ([len(all_qtrs) - 1] if (len(all_qtrs) - 1) % 4 != 0 else [])
axes[0].set_xticks(tick_positions)
axes[0].set_xticklabels([all_qtrs[i] for i in tick_positions], rotation=20, ha="right", fontsize=8.8)
axes[0].set_ylabel("Gap: Disabled − Non-disabled (pp)")
axes[0].set_title("Pre-PPNHI Baseline: Shared Decision-Making Gap (2020 Q3–2025 Q2)", fontsize=10.8, fontweight="bold", color="#2c1e47")
axes[0].legend(loc="lower right", frameon=True, fontsize=8.8)

# Right: Continuous stochastic fan chart (P05 / P50 / P95, 2024-2053) for All ages (5+) & 85+ Disabled Population
for stage, col, lbl in [
    ("All ages (5+)", "#493276", "All ages 5+ (Census WGSS tier)"),
    ("65-84 years", "#1f5f6b", "Ages 65–84"),
    ("85 years and over", "#d97706", "Ages 85+ (nearly triples by 2051)"),
]:
    sp = nat_proj.query("life_stage == @stage").pivot(index="year_int", columns="scenario", values="projected_disabled_pop").sort_index()
    yrs = sp.index.values
    axes[1].fill_between(yrs, sp["P05"] / 1e3, sp["P95"] / 1e3, color=col, alpha=0.18)
    axes[1].plot(yrs, sp["P50"] / 1e3, color=col, linewidth=2.4, label=f"{lbl} (P50 ± 90% PI)")

axes[1].axvline(2030, color="#6b7280", linestyle=":", linewidth=1.3, label="NZDS 2026–2030 Horizon")
axes[1].set_title("Projected Disabled Population (2024–2053, P05/P50/P95 Fan)", fontsize=10.8, fontweight="bold", color="#2c1e47")
axes[1].set_xlabel("Projection Year")
axes[1].set_ylabel("Projected Census-WGSS Disabled Population (Thousands)")
axes[1].legend(loc="upper left", frameon=True, fontsize=8.3)

plt.tight_layout()
plt.show()"""
    ),
    new_markdown_cell(
        """**Visual Insight — Linking Strategy Horizons to Long-Run Structural Demand:**
On the left, while hospital inpatient decision-making gaps partially recovered from their `2020–2022` COVID-19 trough (`−17.4 pp` → `−9.6 pp`), primary care (`−5.4 pp`) and outpatient (`−6.9 pp`) gaps remain stubbornly flat—providing a clear baseline ahead of **PPNHI**. On the right, the stochastic `90%` demographic prediction fan (`P05–P95`) is narrow before `2035` because the cohorts turning `65+` and `85+` are already born: under constant age-specific disability rates, ageing adds **`+32,140` high-need disabled people by 2030** and **`+148,267` by 2051**."""
    ),
    new_markdown_cell(
        """### Q&A

* **Do tāngata whaikaha Māori and Pacific disabled people face additive or compounding inequities?** Both—with statistically decisive **super-additive compounding** on severe housing deprivation (`6.6%` for tāngata whaikaha Māori, `IC = +0.88 pp`; `10.0%` for Pacific disabled people, `IC = +1.48 pp`, `9.1×` the `1.1%` European non-disabled rate) and high rented-dwelling concentration (`55.9%` and `66.9%`). In employment, comparing pooled `15+` adults creates an age-confounding illusion (`38.6%` Māori vs. `32.7%` European disabled); within prime working age (`30–64`), tāngata whaikaha Māori (`45.3%`, `−40.0 pp` vs. ref) and Pacific disabled adults (`47.1%`, `−38.2 pp`) experience deeper exclusion than European disabled peers (`53.3%`).
* **How did tenure and landlord sector co-move with the widening damp-housing gap (`2018 → 2023`)?** Disabled renters shifted out of Kāinga Ora public housing (`23.5% → 20.9%`, `−2.6 pp`) and into private-landlord rentals (`69.4% → 73.0%`, `+3.6 pp`), while the overall disabled vs. non-disabled renting gap widened (`+6.3 pp → +7.1 pp`). Across regions, rental reliance shows a suggestive positive association with dampness (`r = +0.473`, `p = 0.064`), alongside older rural housing stock in Gisborne (`40.4%` damp), Northland (`33.1%`), and West Coast (`30.4%`).
* **What is the pre-PPNHI baseline in healthcare, and how fast will ageing increase demand?** Across 20 consecutive HQSC quarters (`2020 Q3 – 2025 Q2`), shared decision-making gaps average `−12.70 pp` in inpatient care, `−6.09 pp` in primary care, and `−5.81 pp` in outpatient care (`8` quarters since `2023 Q3`). Meanwhile, holding 2023 age-specific rates constant, demographic ageing lifts national Census-WGSS disabled headcounts from `352,144` (`2025`) to `384,284` (`2030`) and `500,411` (`2051`, or `~1.21M` HDS-calibrated), with `85+` disabled headcounts nearly tripling (`22,980 → 62,949`, `+173.9%`).

### Data Analysis Key Findings

* **Extreme housing vulnerability for minoritised disabled cohorts:** One in ten (`10.0%`) Pacific disabled people and `6.6%` of tāngata whaikaha Māori experienced severe housing deprivation in 2023 (`9.1×` and `6.0×` the `1.1%` European non-disabled rate).
* **Private-rental exposure grew among disabled renters:** Between 2018 and 2023, Kāinga Ora's share of disabled renters fell `2.6 pp` (`23.5% → 20.9%`) while private-rental reliance rose `3.6 pp` (`69.4% → 73.0%`).
* **Persistent clinical communication gaps pre-PPNHI:** In `2025 Q2`, disabled adults remained `−5.4 pp` less likely in primary care, `−6.9 pp` less likely in outpatient clinics, and `−9.6 pp` less likely in inpatient stays to feel involved in treatment decisions.
* **Locked-in ageing demand:** With `P05–P95` demographic bounds of `[464,518, 537,144]` by 2051, `65–84` disabled headcounts grow `+57.6%` (`113,478 → 178,861`) and `85+` headcounts grow `+173.9%` (`22,980 → 62,949`) between 2025 and 2051.

### Insights or Next Steps

* **Pair Kāinga Ora accessibility matching with targeted rural home remediation (and verify in IDI):** Address NZDS Housing goals by reversing the `−2.6 pp` drop in disabled Kāinga Ora share in high-rent cities (`Auckland`, `Wellington`), targeting Healthy Homes / insulation retrofits to older housing stock in `Gisborne`, `Northland`, and `West Coast`, and testing individual-level `tenure × dampness` mediation in the Stats NZ IDI.
* **Use HQSC quarterly series as an interrupted time-series evaluator for PPNHI:** As Health NZ rolls out NHI accessibility flags under *Health Action 5*, track whether the flat `−5.4 pp` primary-care and `−6.9 pp` outpatient involvement gaps inflect upward among participating PHOs and hospital districts."""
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
