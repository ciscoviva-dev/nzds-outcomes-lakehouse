"""Build and execute 01_nzds_exploratory_data_analysis.ipynb against gold/outcomes_mart (Delta v2)."""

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
OUT_NB = NOTEBOOKS_DIR / "01_nzds_exploratory_data_analysis.ipynb"

cells = [
    new_markdown_cell(
        """# Exploratory Data Analysis: NZ Disability Strategy (2026–2030) Delta Lakehouse

**Objective:** Explore outcome disparities between disabled and non-disabled New Zealanders across all **61 indicators** (`45` official Whaikaha baseline measures + `16` extended Stats NZ SDMX API series) and **21 geographies** stored in our `gold/outcomes_mart` Delta Lake table (`v2`).

Specifically, we investigate four core analytical questions:
1. **Schema & Confidentiality Suppression Bias:** Where do missing (`NULL` / `'S'`) values occur, and which demographic cohorts are disproportionately masked by statistical suppression rules?
2. **Cross-Domain Baseline Disparities:** Where are the widest outcome gaps across Health, Employment, Education, Housing, Justice, and Vision & Principles?
3. **Age-Confounding (Simpson's Paradox):** How strongly does the older age profile of the disabled population distort unstandardised comparisons relative to age-standardised rates?
4. **Regional & Multi-Year Dynamics:** How do employment, qualification, and housing quality gaps vary across New Zealand's 16 Regional Councils, and how has the hourly wage gap evolved from 2017 to 2026?"""
    ),
    new_markdown_cell("## 1. Load Gold Delta Lakehouse Mart & Inspect Schema"),
    new_code_cell(
        """import sys
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

%matplotlib inline
plt.rcParams["figure.dpi"] = 120
sns.set_theme(style="whitegrid", rc={"axes.edgecolor": "#d1d5db", "grid.color": "#eceae0"})

PIPELINE_DIR = (Path.cwd().parent / "pipeline") if (Path.cwd().parent / "pipeline").exists() else (Path.cwd() / "pipeline")
if str(PIPELINE_DIR) not in sys.path:
    sys.path.insert(0, str(PIPELINE_DIR))

from nzds_pipeline.config import PipelineConfig
from nzds_pipeline.lakehouse import Lakehouse

config = PipelineConfig.from_env()
lake = Lakehouse(config)

df = lake.open("gold", "outcomes_mart").to_pandas()
n_base = df.query("tier == 'baseline'")["indicator"].nunique()
n_ext = df.query("tier == 'extended'")["indicator"].nunique()
print(f"Loaded gold/outcomes_mart (Delta v{lake.open('gold', 'outcomes_mart').version()}): {df.shape[0]:,} rows × {df.shape[1]} columns")
print(f"Indicators: {df['indicator'].nunique()} total ({n_base} baseline + {n_ext} extended) across {df['geography'].nunique()} geographies")
print("\\nColumn dtypes:")
print(df.dtypes.to_string())
df.head(5)"""
    ),
    new_markdown_cell(
        """**Schema & Structure Commentary:**
The `gold/outcomes_mart` Delta table (`v2`) contains **61,033 rows and 22 columns**, unifying the **45 official Whaikaha baseline indicators** (`tier = 'baseline'`) with **16 extended Stats NZ SDMX API series** (`tier = 'extended'`) across **21 geographies** (National, 16 Regional Councils, and 4 Te Whatu Ora Health Regions). Numerical columns (`numerator_count`, `denominator_count`, `value`, `low`, `high`) are typed as `float64`, while categorical dimensions (`geography`, `age`, `ethnicity`, `gender`, `disability_status`, `standardisation`) are preserved cleanly without pre-imputation."""
    ),
    new_markdown_cell("## 2. Missing Values & Confidentiality Suppression Equity Audit"),
    new_code_cell(
        """null_summary = pd.DataFrame({
    "null_count": df.isna().sum(),
    "null_pct": (df.isna().mean() * 100).round(2)
}).query("null_count > 0")

sup_check = pd.crosstab(df["value"].isna(), df["suppression"], margins=True)
print("Columns with NULL values:")
print(null_summary.to_string())
print("\\nCross-check of value IS NULL vs suppression == 'S':")
print(sup_check.to_string())

base_sup_dis = df.query("tier == 'baseline' and suppression == 'S'")["disability_status"].value_counts()
base_sup_eth = df.query("tier == 'baseline' and suppression == 'S'")["ethnicity"].value_counts()
ext_sup_eth = (
    df.query("tier == 'extended'")
    .assign(is_sup=lambda d: d["suppression"] == "S")
    .groupby("ethnicity")["is_sup"]
    .agg(suppressed_rows="sum", total_rows="count", suppression_rate=lambda s: round(s.mean() * 100, 1))
    .sort_values("suppression_rate", ascending=False)
)
print("\\nBaseline suppressed cells by disability status:", base_sup_dis.to_dict())
print("Baseline suppressed cells by ethnicity:", base_sup_eth.to_dict())
print("\\nExtended Census/HLFS suppression rate by ethnicity:")
print(ext_sup_eth.to_string())"""
    ),
    new_markdown_cell(
        """**Missing-Data & Suppression Handling Decision:**
* **100% of the 13,084 missing `value` entries** (`47,949` populated + `13,084` suppressed = `61,033` rows) correspond one-to-one with `suppression == 'S'` (`109` in the official Whaikaha baseline and `12,975` in small regional × demographic Census slices where counts are confidentialised `'c'` or have `"Total stated"` denominators `< 20`). Meanwhile, `numerator_count`/`denominator_count` are intentionally `NULL` on sample-survey rows, and `low`/`high` 95% confidence bounds are intentionally `NULL` on full-enumeration Census counts.
* **Why we do NOT impute `value`:** Imputing or zero-filling confidentialised official statistics would fabricate data for small populations. Instead, we retain `suppression == 'S'` for governance auditing and filter to `value.notna()` when computing rate distributions and gaps.
* **Equity finding & structural caveat:** In the Whaikaha baseline, **all 109 suppressed cells occur in the `Disabled` cohort** (`0` in `Non-disabled`), with **Pacific Peoples (47 cells)** most heavily affected *(noting that smaller disabled sample sizes and fine subgroup breakdowns structurally hit survey suppression thresholds first)*. In the extended Census cubes (`8,186` slices per ethnic group), suppression masks **45.4%** of MELAA slices and **30.0%** of Pacific peoples slices compared with **15.0%** of European slices (`2.00×` higher for Pacific)."""
    ),
    new_code_cell(
        """fig, axes = plt.subplots(1, 2, figsize=(13, 4.6))

# Left: Baseline suppressed count by ethnicity
eth_order = base_sup_eth.index.tolist()
axes[0].barh(eth_order[::-1], base_sup_eth.values[::-1], color="#493276", height=0.6)
axes[0].set_title("Whaikaha Baseline: Suppressed Cells (All 109 = Disabled)", fontsize=11, fontweight="bold", color="#2c1e47")
axes[0].set_xlabel("Number of suppressed cells ('S')")
for idx, val in enumerate(base_sup_eth.values[::-1]):
    axes[0].text(val + 0.8, idx, str(val), va="center", fontsize=9.5, fontweight="bold")
axes[0].set_xlim(0, max(base_sup_eth.values) * 1.18)

# Right: Regional Census suppression rate by ethnicity
ext_plot = ext_sup_eth.sort_values("suppression_rate", ascending=True)
colors = ["#9d2020" if r > 25 else "#1f5f6b" for r in ext_plot["suppression_rate"]]
axes[1].barh(ext_plot.index, ext_plot["suppression_rate"], color=colors, height=0.6)
axes[1].set_title("Extended Census Cubes: Suppression Rate by Ethnicity", fontsize=11, fontweight="bold", color="#2c1e47")
axes[1].set_xlabel("Share of regional/age/gender slices suppressed (%)")
for idx, val in enumerate(ext_plot["suppression_rate"]):
    axes[1].text(val + 0.8, idx, f"{val:.1f}%", va="center", fontsize=9.5, fontweight="bold")
axes[1].set_xlim(0, 54)

plt.tight_layout()
plt.show()"""
    ),
    new_markdown_cell(
        """**Visual Insight — Statistical Visibility Gap:**
The side-by-side comparison highlights a structural visibility paradox: smaller ethnic cohorts within the disabled population—particularly **MELAA (45.4% suppressed)**, **Pacific peoples (30.0% regional; 47 baseline cells)**, and **Asian (29.0% regional)**—experience the highest data-suppression rates when cross-tabulated by region, age, and gender. This motivates hierarchical partial pooling in Notebook 02 rather than relying solely on unpooled subgroup slices."""
    ),
    new_markdown_cell("## 3. Distribution & Outlier Disparities Across Baseline Percentage Measures"),
    new_code_cell(
        """# Extract latest national adult slice for each baseline Percentage indicator
base_pct = df.query(
    "tier == 'baseline' and unit == 'Percentage' and geography == 'New Zealand' "
    "and ethnicity == 'All' and gender == 'All' and value.notna()"
).copy()

# Prefer Age-standardised where available, and broad adult band (15+ or 15-64)
def pick_headline_slice(g: pd.DataFrame) -> pd.DataFrame:
    std_choice = "Age-standardised" if "Age-standardised" in g["standardisation"].values else g["standardisation"].iloc[0]
    sub = g[g["standardisation"] == std_choice]
    for age_pref in ["15 years and over", "15-64 years"]:
        if age_pref in sub["age"].values:
            sub = sub[sub["age"] == age_pref]
            break
    else:
        sub = sub[sub["age"] == sub["age"].iloc[0]]
    cat_choice = sub["category"].mode().iloc[0]
    sub = sub[sub["category"] == cat_choice]
    per_choice = "1 year" if "1 year" in sub["collection_period"].values else sub["collection_period"].iloc[0]
    sub = sub[sub["collection_period"] == per_choice]
    latest = sorted(sub["date"].unique())[-1]
    return sub[sub["date"] == latest]

headline_rows = pd.concat([pick_headline_slice(g) for _, g in base_pct.groupby("indicator")], ignore_index=True)
piv = (
    headline_rows.pivot_table(
        index=["outcome_area", "indicator", "date"],
        columns="disability_status",
        values="value"
    )
    .dropna()
    .reset_index()
)
piv["gap_pp"] = (piv["Disabled"] - piv["Non-disabled"]).round(1)
piv["abs_gap_pp"] = piv["gap_pp"].abs()

print(f"Baseline percentage indicators compared: {len(piv)}")
print("\\nTop 8 widest absolute percentage-point gaps (headline slice):")
print(piv.sort_values("abs_gap_pp", ascending=False)[["outcome_area", "indicator", "date", "Disabled", "Non-disabled", "gap_pp"]].head(8).to_string(index=False))

# Explicit check of working-age (15-64) vs pooled (15+) on Employment & Self-rated Health
age_check = (
    base_pct[
        base_pct["indicator"].isin([
            "Percentage of adults who were employed",
            "Percentage of adults with good, very good, or excellent self-rated health",
        ])
        & (base_pct["collection_period"].isin(["Quarter", "1 year"]))
    ]
    .sort_values("date")
    .groupby(["indicator", "age", "disability_status"], as_index=False)
    .last()
    .pivot_table(index=["indicator", "age", "date"], columns="disability_status", values="value")
    .assign(gap_pp=lambda x: (x["Disabled"] - x["Non-disabled"]).round(1))
)
print("\\nWorking-age (15–64) vs Pooled (15+) Check on Employment & Self-Rated Health:")
print(age_check.to_string())"""
    ),
    new_markdown_cell(
        """**Headline Disparity Distribution, Outliers & Cross-Sectional Caveat:**
Across the **43 baseline percentage indicators**, the largest absolute disparities exceed **25–45 percentage points**:
* **Employment (`2025 HLFS`):** `23.4%` vs. `69.3%` (**`−45.9 pp`** on the pooled `15+` headline slice—the single widest gap in the framework) and `38.2%` vs. `78.5%` (**`−40.3 pp`** within working age `15–64`).
* **Youth EET (`15–24`, `2025 HLFS`) & School Safety (`13–19`, `2025 YHWS`):** `47.9%` vs. `84.2%` (**`−36.3 pp`**) in employment/education/training, and `45.7%` vs. `73.2%` (**`−27.5 pp`**) feeling safe at school. *(Interpretive caveat: these school, youth, and adult indicators come from separate cross-sectional surveys and cohorts at one point in time rather than a longitudinal cohort tracked from school into adulthood.)*
* **Self-rated health & subjective wellbeing (`2023/24 NZHS`):** `60.1%` vs. `87.8%` (**`−27.7 pp`** at `15+`; **`−31.1 pp`** at `15–64`, `56.4%` vs. `87.5%`), alongside a **`−24.2 pp`** life-satisfaction gap (`61.0%` vs. `85.2%`) and **`+21.8 pp`** higher psychological distress (`33.0%` vs. `11.2%`)."""
    ),
    new_code_cell(
        """fig, axes = plt.subplots(1, 2, figsize=(14, 6.2), gridspec_kw={"width_ratios": [1, 1.45]})

# Left: Box + strip distribution of absolute gaps by Outcome Area
area_order = piv.groupby("outcome_area")["abs_gap_pp"].median().sort_values(ascending=False).index.tolist()
sns.boxplot(
    data=piv, y="outcome_area", x="abs_gap_pp", order=area_order,
    color="#e6f2f5", width=0.5, fliersize=0, ax=axes[0]
)
sns.stripplot(
    data=piv, y="outcome_area", x="abs_gap_pp", order=area_order,
    color="#1f5f6b", size=6.5, jitter=0.15, alpha=0.85, ax=axes[0]
)
axes[0].set_title("Distribution of Absolute Disparity (|pp|) by Area", fontsize=11, fontweight="bold", color="#2c1e47")
axes[0].set_xlabel("Absolute gap |Disabled − Non-disabled| (percentage points)")
axes[0].set_ylabel("")

# Right: Dumbbell chart of Top 12 widest baseline disparities
top12 = piv.sort_values("abs_gap_pp", ascending=True).tail(12).copy()
short_labels = [s[:54] + "…" if len(s) > 55 else s for s in top12["indicator"]]
y_pos = np.arange(len(top12))

axes[1].hlines(y=y_pos, xmin=top12["Disabled"], xmax=top12["Non-disabled"], color="#9ca3af", linewidth=2.2)
axes[1].scatter(top12["Disabled"], y_pos, color="#1f5f6b", s=65, label="Disabled", zorder=3)
axes[1].scatter(top12["Non-disabled"], y_pos, color="#d97706", s=65, label="Non-disabled", zorder=3)
axes[1].set_yticks(y_pos)
axes[1].set_yticklabels(short_labels, fontsize=9)
axes[1].set_xlabel("Percentage (%)")
axes[1].set_title("Top 12 Widest Baseline Disparities (Disabled vs Non-disabled)", fontsize=11, fontweight="bold", color="#2c1e47")
axes[1].legend(loc="upper center", bbox_to_anchor=(0.5, -0.11), ncol=2, frameon=True)

plt.tight_layout()
plt.show()"""
    ),
    new_markdown_cell(
        """**Visual Insight — Domain Concentration:**
The boxplot-and-strip distribution (left) shows that **Employment**, **Health**, and **Vision and principles** exhibit the highest median disparities and widest upper-tail outliers (`25–46 pp`), whereas institutional service-interaction measures (e.g., patient experience surveys within Health and Justice) cluster more tightly between `2 pp` and `13 pp`. The dumbbell plot (right) demonstrates that wide gaps occur in both directions: lower attainment on positive outcomes (employment, good health, life satisfaction) and elevated exposure on adverse outcomes (psychological distress)."""
    ),
    new_markdown_cell("## 4. Age-Confounding & Simpson's Paradox in Unstandardised Rates"),
    new_code_cell(
        """std_inds = df.query("tier == 'baseline' and standardisation == 'Age-standardised'")["indicator"].unique()
total_base_inds = df.query("tier == 'baseline'")["indicator"].nunique()
print(f"Baseline indicators publishing Age-standardised series: {len(std_inds)} of {total_base_inds}\\n")

std_sub = df[
    df["indicator"].isin(std_inds)
    & (df["unit"] == "Percentage")
    & (df["geography"] == "New Zealand")
    & (df["age"] == "15 years and over")
    & (df["ethnicity"] == "All")
    & (df["gender"] == "All")
    & df["value"].notna()
].copy()

# Keep primary overall category per measure and latest date
std_latest = []
for ind, g in std_sub.groupby("indicator"):
    pref_cat = [c for c in ["Any offence", "At least one type of discrimination", "No category"] if c in g["category"].values]
    cat = pref_cat[0] if pref_cat else g["category"].iloc[0]
    g2 = g[g["category"] == cat]
    latest_dt = sorted(g2["date"].unique())[-1]
    std_latest.append(g2[g2["date"] == latest_dt])

std_df = pd.concat(std_latest, ignore_index=True)
std_piv = (
    std_df.pivot_table(index=["indicator", "date", "standardisation"], columns="disability_status", values="value")
    .assign(gap_pp=lambda x: (x["Disabled"] - x["Non-disabled"]).round(2))
    .reset_index()
)
comp = std_piv.pivot(index="indicator", columns="standardisation", values="gap_pp")
comp["amplification_ratio"] = (comp["Age-standardised"].abs() / comp["Non-standardised"].abs()).round(1)
print(comp.to_string())"""
    ),
    new_markdown_cell(
        """**Age-Confounding Finding (`17.9×` Masking Effect):**
Only **5 of the 45** baseline indicators publish age-standardised rates (`4` percentage measures above plus `1` mean safety rating). All four percentage-based Justice/Discrimination indicators show dramatic **attenuation in unstandardised comparisons**:
* **Experienced at least one offence in the last 12 months (`2024`):** The raw unstandardised gap is just **`+0.58 pp`** (`30.02%` vs. `29.44%`), whereas the **age-standardised gap is `+10.37 pp` (`39.64%` vs. `29.27%`)—a `17.9×` amplification**! Because criminal victimisation is concentrated among younger adults while disability prevalence rises steeply in older age groups, pooling all `15+` adults without age-standardisation creates classic Simpson's-paradox confounding.
* **High trust in the justice system** widens from `−1.81 pp` (raw) to **`−8.19 pp` (`4.5×`)**, and **unfair treatment by the criminal justice system** widens by **`3.2×`** once age-standardised."""
    ),
    new_code_cell(
        """plot_comp = comp.reset_index()
short_names = [
    "Experienced ≥1 offence (12m)",
    "Experienced discrimination (12m)",
    "High trust in justice system",
    "Treated unfairly by criminal justice",
]
x = np.arange(len(plot_comp))
w = 0.35

fig, ax = plt.subplots(figsize=(10.5, 4.8))
b1 = ax.bar(x - w / 2, plot_comp["Non-standardised"], width=w, color="#9ca3af", label="Non-standardised (Raw 15+)")
b2 = ax.bar(x + w / 2, plot_comp["Age-standardised"], width=w, color="#493276", label="Age-standardised")
ax.axhline(0, color="#374151", linewidth=1)
ax.set_xticks(x)
ax.set_xticklabels(short_names, rotation=12, ha="right", fontsize=9.5)
ax.set_ylabel("Gap: Disabled − Non-disabled (pp)")
ax.set_title("Impact of Age-Standardisation on Measured Disability Gaps (Simpson's Paradox)", fontsize=11.5, fontweight="bold", color="#2c1e47")
ax.legend(frameon=True)

for bars in (b1, b2):
    for bar in bars:
        h = bar.get_height()
        offset = 0.5 if h >= 0 else -1.1
        ax.text(bar.get_x() + bar.get_width() / 2, h + offset, f"{h:+.1f}", ha="center", fontsize=8.5, fontweight="bold")

ax.set_ylim(min(plot_comp["Age-standardised"].min(), -15) - 2, max(plot_comp["Age-standardised"].max(), 12) + 2.5)
plt.tight_layout()
plt.show()"""
    ),
    new_markdown_cell(
        """**Visual Insight — Why Site-Wide Unstandardised Caution Matters:**
With **40 of 45** baseline measures lacking age-standardised series, raw `15+` comparisons substantially understate—or invert—the true age-matched disparity wherever an outcome is strongly age-graded (crime victimisation, discrimination, employment, internet access). When age-standardised series are absent, analysts must compare narrower life-stage bands (`15-29`, `30-64`, `15-64 years`)."""
    ),
    new_markdown_cell("## 5. Regional Equity Landscape & 10-Year Wage Trajectory (Extended Lakehouse)"),
    new_code_cell(
        """# 1. Regional 2023 Census gaps across 16 Regional Councils for 3 core outcomes
reg_inds = {
    "Percentage of adults employed (Census regional)": ("Employed (15+)", "15 years and over"),
    "Percentage of adults with a bachelor's degree or higher (Census regional)": ("Bachelor's+ (15+)", "15 years and over"),
    "Percentage of people living in damp dwellings (Census regional)": ("Damp dwelling (All ages)", "All ages"),
}

reg_frames = []
for full_name, (short_lbl, target_age) in reg_inds.items():
    sub = df[
        (df["indicator"] == full_name)
        & (df["date"] == "2023")
        & (df["age"] == target_age)
        & (df["ethnicity"] == "All")
        & (df["gender"] == "All")
        & (~df["geography"].str.contains("Health Region"))
        & (df["geography"] != "New Zealand")
    ]
    p = sub.pivot(index="geography", columns="disability_status", values="value")
    p[short_lbl] = (p["Disabled"] - p["Non-disabled"]).round(1)
    reg_frames.append(p[[short_lbl]])

reg_matrix = pd.concat(reg_frames, axis=1).sort_values("Employed (15+)")

# 2. HLFS 2017-2026 Median Hourly Earnings (15-64 years)
hourly = (
    df.query(
        "indicator == 'Median hourly earnings from wages and salaries (HLFS 2017–2025)' "
        "and age == '15-64 years'"
    )
    .pivot(index="date", columns="disability_status", values="value")
    .sort_index()
)
hourly["gap_dollars"] = (hourly["Disabled"] - hourly["Non-disabled"]).round(2)
hourly["gap_pct"] = ((hourly["Disabled"] / hourly["Non-disabled"] - 1) * 100).round(1)

print("2023 Regional Gaps by Regional Council (Disabled - Non-disabled, pp):")
print(reg_matrix.to_string())
print("\\n2023 Regional Gap Distribution Summary:")
print(reg_matrix.describe().round(1).to_string())
print("\\nHLFS Median Hourly Earnings Trajectory (15-64 years, 2017–2026):")
print(hourly.to_string())"""
    ),
    new_markdown_cell(
        """**Regional & Longitudinal Trends Commentary:**
* **Regional heterogeneity (`2023 Census`):** Every single one of New Zealand's 16 Regional Councils shows large `15+` employment deficits (**`−29.0 pp` in Gisborne to `−37.4 pp` in Marlborough**), lower degree attainment (**`−8.5 pp` on the West Coast to `−20.3 pp` in Wellington** and `−20.0 pp` in Auckland), and higher damp-housing exposure (`+3.8 pp` in Marlborough up to **`+10.4 pp` in Auckland and West Coast**).
* **10-year hourly wage gap (`2017–2026 HLFS`):** While nominal median hourly wages for disabled `15–64` workers rose from `$21.50` (`2017`) to `$33.31` (`2026`), non-disabled wages rose from `$24.51` to `$35.96`. The hourly pay gap widened sharply in **2022 to `−$4.49/hr` (`−15.1%`)** before moderating to **`−$2.65/hr` (`−7.4%`) in 2026** *(descriptive HLFS series; formal trend uncertainty is modelled in Notebook 02)*."""
    ),
    new_code_cell(
        """fig, axes = plt.subplots(1, 2, figsize=(14.2, 6.0), gridspec_kw={"width_ratios": [1.15, 1]})

# Left: Heatmap of 2023 regional disability gaps (pp) across 16 Regional Councils
sns.heatmap(
    reg_matrix, annot=True, fmt=".1f", cmap="RdBu_r", center=0,
    cbar_kws={"label": "Gap: Disabled − Non-disabled (pp)"}, ax=axes[0]
)
axes[0].set_title("2023 Census Disability Gaps Across 16 Regions (pp)", fontsize=11, fontweight="bold", color="#2c1e47")
axes[0].set_xlabel("")
axes[0].set_ylabel("")

# Right: Continuous time-series line chart of HLFS Median Hourly Earnings (2017-2026)
years = hourly.index.astype(int)
axes[1].plot(years, hourly["Non-disabled"], marker="o", linewidth=2.4, color="#568c9a", label="Non-disabled (15–64)")
axes[1].plot(years, hourly["Disabled"], marker="s", linewidth=2.4, color="#1f5f6b", label="Disabled (15–64)")
axes[1].fill_between(years, hourly["Disabled"], hourly["Non-disabled"], color="#1f5f6b", alpha=0.12, label="Hourly wage gap")
axes[1].set_title("HLFS Median Hourly Earnings Trajectory (2017–2026)", fontsize=11, fontweight="bold", color="#2c1e47")
axes[1].set_xlabel("June Quarter Year")
axes[1].set_ylabel("Median Hourly Earnings ($ NZD)")
axes[1].set_xticks(years)
axes[1].legend(loc="upper left", frameon=True)

plt.tight_layout()
plt.show()"""
    ),
    new_markdown_cell(
        """**Visual Insight — Spatial & Temporal Variation:**
The regional heatmap (left) reveals distinct regional equity profiles: **Wellington (`−20.3 pp`)** and **Auckland (`−20.0 pp`)** show the largest tertiary qualification gaps (driven by high non-disabled degree concentration in major cities), while **Auckland (`+10.4 pp`)** and **West Coast (`+10.4 pp`)** tie for the widest damp-housing disparity despite vastly different population sizes. On the right, the continuous 2017–2026 wage series shows persistent structural separation between the two cohorts, with temporary divergence in 2022–2023."""
    ),
    new_markdown_cell(
        """### Q&A

* **Where do missing values occur in the Lakehouse, and how should they be treated?** All `13,084` missing `value` cells in `gold/outcomes_mart` (`v2`) match confidentiality or small-denominator suppression (`suppression == 'S'`: `109` in the Whaikaha baseline and `12,975` in regional Census cross-tabulations). They must never be imputed or zero-filled, because suppression itself is concentrated in the disabled cohort (`109/109` baseline cells) and disproportionately affects MELAA (`45.4%`), Pacific peoples (`30.0%`), and Asian (`29.0%`) slices relative to European (`15.0%`).
* **How strongly does age-confounding affect unstandardised disability comparisons?** Severely: on 12-month crime victimisation, the unstandardised `15+` gap is `+0.58 pp`, whereas the age-standardised gap is `+10.37 pp` (`17.9×` larger). High trust in the justice system similarly widens from `−1.81 pp` to `−8.19 pp` (`4.5×`).
* **How do disparities vary across regions and over time?** Across all 16 Regional Councils in 2023, disabled people face lower `15+` employment (`−29.0 pp` to `−37.4 pp`), lower bachelor's attainment (`−8.5 pp` to `−20.3 pp`), and higher damp-housing exposure (`+3.8 pp` to `+10.4 pp`). Nationally, the `15–64` hourly wage gap widened from `−$1.57/hr` in 2019 to `−$4.49/hr` in 2022 before narrowing to `−$2.65/hr` (`$33.31` vs. `$35.96`) in 2026.

### Data Analysis Key Findings

* **Dataset completeness & suppression skew:** Out of `61,033` canonical rows across `61` indicators in `gold/outcomes_mart` (`v2`), `47,949` carry published values and `13,084` are suppressed (`'S'`). Every single baseline suppression (`109` cells) occurs in the `Disabled` arm, led by Pacific Peoples (`47` cells).
* **Widest baseline gaps:** Adult employment exhibits the largest absolute deficit at `−45.9 pp` (`23.4%` vs. `69.3%` at `15+`) and `−40.3 pp` (`38.2%` vs. `78.5%` at `15–64`), followed by `15–24` youth EET participation (`−36.3 pp`), adult self-rated health (`−27.7 pp` at `15+`; `−31.1 pp` at `15–64`), school safety (`−27.5 pp`), and life satisfaction (`−24.2 pp`).
* **Simpson's paradox in raw `15+` series:** Because only `5` of `45` baseline indicators publish age-standardised rates, raw `15+` comparisons can mask major disparities—most notably attenuating the `+10.37 pp` age-standardised crime victimisation gap down to `+0.58 pp`.
* **Regional & longitudinal patterns:** Auckland and West Coast share the highest 2023 damp-dwelling gap (`+10.4 pp` vs. `+8.0 pp` nationally), while 2017–2026 HLFS hourly earnings show a persistent `$1.57–$4.49/hr` pay disadvantage for disabled workers (`−$2.65/hr` or `−7.4%` in 2026).

### Insights or Next Steps

* **Prioritise age-band matching when age-standardisation is unavailable:** When briefing on the `40` unstandardised baseline measures, always compare life-stage cohorts (`15–29`, `30–64`, or `15–64` years) rather than pooled `15+` totals to avoid age-structure distortion.
* **Apply Bayesian hierarchical partial pooling to regional and minoritised slices:** Because small regions (e.g., West Coast, Marlborough, Tasman) and minoritised ethnic groups face smaller denominators and base-3 rounding noise, use hierarchical shrinkage models (`02_bayesian_disparity_modelling.ipynb`) to quantify posterior probabilities that regional gaps exceed the national benchmark."""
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
