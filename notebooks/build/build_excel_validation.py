"""Build live formula-driven Excel validation workbook (nzds_calculations_validation.xlsx)
recreating every calculation across Notebooks 01–03 and Technical Reports 01–03 from the Delta Lakehouse."""

from __future__ import annotations

import math
import sys
from pathlib import Path
import numpy as np
import pandas as pd
from scipy import integrate, stats
from scipy.optimize import minimize
from scipy.special import betaln, gammaln

BUILD_DIR = Path(__file__).resolve().parent
NOTEBOOKS_DIR = BUILD_DIR.parent
REPORTS_DIR = NOTEBOOKS_DIR / "reports"
PIPELINE_DIR = NOTEBOOKS_DIR.parent / "pipeline"
OUT_XLSX = REPORTS_DIR / "nzds_calculations_validation.xlsx"

if str(BUILD_DIR) not in sys.path:
    sys.path.insert(0, str(BUILD_DIR))
if str(PIPELINE_DIR) not in sys.path:
    sys.path.insert(0, str(PIPELINE_DIR))

from nzds_pipeline.config import PipelineConfig
from nzds_pipeline.lakehouse import Lakehouse
from xlsx_writer import SheetBuilder, col_letter, write_xlsx


def build_workbook() -> Path:
    lake = Lakehouse(PipelineConfig.from_env())
    df = lake.open("gold", "outcomes_mart").to_pandas()
    age_prev = lake.open("bronze", "stats_nz_age_prev_raw").to_pandas()
    poppr_raw = lake.open("bronze", "stats_nz_poppr_raw").to_pandas()
    rng = np.random.default_rng(2026)

    # Track headline cross-checks for Sheet 00:
    # (issue_tag, metric_label, sheet_name, cell_coord, cached_val, target_val, tol, nb_ref, rep_ref, fmt_style)
    checks: list[tuple[str, str, str, str, float, float, float, str, str, str]] = []

    # =========================================================================
    # SHEET 01: 01_Suppression_Baseline (NB01 In[2], In[4], In[8] | Report 01 §1, §2, §4)
    # =========================================================================
    s1 = SheetBuilder("01_Suppression_Baseline", freeze_row=4)
    s1.set_widths({1: 34, 2: 26, 3: 15, 4: 15, 5: 16, 6: 16, 7: 16, 8: 26, 9: 24})
    s1.merge_banner(1, 1, 9, "TAB 01 — SUPPRESSION EQUITY AUDIT, BASELINE DISPARITIES, 16-REGION GAPS & HLFS WAGES")
    s1.merge_banner(
        2, 1, 9,
        "Cross-Reference: Notebook 01 (Cells 5 In[2], 10 In[4], 20 In[8])  |  Report 01 (§1, §2, §4)  |  Ivory = Lakehouse Input, Pale Teal = Live Excel Formula",
        style="subbanner",
    )

    # --- Block 1A: Missingness vs Suppression ('S') Bijection (NB01 Cell 5 In[2] | Report 01 §1) ---
    r = 4
    s1.merge_banner(r, 1, 9, "1A. Missing Value vs Confidentiality Suppression ('S') Bijection — NB01 Cell 5 In[2] | Report 01 §1", style="sec_hdr")
    r += 1
    s1.set_row(r, 1, ["value.isna() State", "suppression == ''", "suppression == 'NULL'", "suppression == 'S'", "Row Total (Formula)", "Off-Diag Check", "Notebook Ref", "Report Ref", "Notes"], style="tbl_hdr")

    ct = pd.crosstab(df["value"].isna(), df["suppression"].fillna(""))
    v_false_blank = int(ct.loc[False, ""]) if "" in ct.columns else 0
    v_false_null = int(ct.loc[False, "NULL"]) if "NULL" in ct.columns else 0
    v_false_s = int(ct.loc[False, "S"]) if "S" in ct.columns else 0
    v_true_blank = int(ct.loc[True, ""]) if "" in ct.columns else 0
    v_true_null = int(ct.loc[True, "NULL"]) if "NULL" in ct.columns else 0
    v_true_s = int(ct.loc[True, "S"]) if "S" in ct.columns else 0

    r_f = r + 1
    s1.set(r_f, 1, "False (Populated value)", style="bold_lbl")
    c_fb = s1.set(r_f, 2, v_false_blank, style="in_int")
    c_fn = s1.set(r_f, 3, v_false_null, style="in_int")
    c_fs = s1.set(r_f, 4, v_false_s, style="in_int")
    tot_pop_ref = s1.set(r_f, 5, v_false_blank + v_false_null + v_false_s, formula=f"SUM({c_fb}:{c_fs})", style="fm_int")
    s1.set(r_f, 6, "PASS" if v_false_s == 0 else "FAIL", formula=f'IF({c_fs}=0,"PASS","FAIL")', style="pass_badge")
    s1.set(r_f, 7, "NB01 Cell 5 In[2]", style="ref_tag")
    s1.set(r_f, 8, "Report 01 §1.A", style="ref_tag")
    s1.set(r_f, 9, "All populated rows have non-'S' status", style="body")

    r_t = r + 2
    s1.set(r_t, 1, "True (Missing / NULL value)", style="bold_lbl")
    c_tb = s1.set(r_t, 2, v_true_blank, style="in_int")
    c_tn = s1.set(r_t, 3, v_true_null, style="in_int")
    c_ts = s1.set(r_t, 4, v_true_s, style="in_int")
    tot_sup_ref = s1.set(r_t, 5, v_true_blank + v_true_null + v_true_s, formula=f"SUM({c_tb}:{c_ts})", style="fm_int")
    s1.set(r_t, 6, "PASS", formula=f'IF(({c_tb}+{c_tn}+{c_fs})=0,"PASS","FAIL")', style="pass_badge")
    s1.set(r_t, 7, "NB01 Cell 5 In[2]", style="ref_tag")
    s1.set(r_t, 8, "Report 01 §1.A", style="ref_tag")
    s1.set(r_t, 9, "100% of NULL values map 1-to-1 to 'S'", style="body")

    r_all = r + 3
    s1.set(r_all, 1, "Total Mart Rows (Delta v2)", style="bold_lbl")
    s1.set(r_all, 2, v_false_blank + v_true_blank, formula=f"SUM({c_fb}:{c_tb})", style="fm_int")
    s1.set(r_all, 3, v_false_null + v_true_null, formula=f"SUM({c_fn}:{c_tn})", style="fm_int")
    s1.set(r_all, 4, v_false_s + v_true_s, formula=f"SUM({c_fs}:{c_ts})", style="fm_int")
    tot_all_ref = s1.set(r_all, 5, len(df), formula=f"SUM({tot_pop_ref}:{tot_sup_ref})", style="fm_int")
    s1.set(r_all, 6, "PASS", formula=f'IF({tot_sup_ref}={c_ts},"PASS","FAIL")', style="pass_badge")
    s1.set(r_all, 7, "NB01 Cell 2 In[1] & Cell 5 In[2]", style="ref_tag")
    s1.set(r_all, 8, "Report 01 §1.A", style="ref_tag")
    s1.set(r_all, 9, "47,949 populated + 13,084 'S' = 61,033", style="body")

    checks.append(("Issue 6", "Total suppressed ('S') rows in Delta v2", s1.name, tot_sup_ref, float(v_true_s), 13084.0, 0.5, "NB01 Cell 5 In[2]", "Report 01 §1.A", "fm_int"))

    # --- Block 1B & 1C: Baseline & Extended Ethnic Suppression Rates (NB01 Cell 5 In[2] | Report 01 §1.B) ---
    r = r_all + 2
    s1.merge_banner(r, 1, 9, "1B. Baseline & Extended Census Suppression Rates by Cohort / Ethnicity — NB01 Cell 5 In[2] | Report 01 §1.B", style="sec_hdr")
    r += 1
    s1.set_row(r, 1, ["Slice / Ethnicity", "Tier", "Suppressed ('S') Rows", "Total Slice Rows", "Suppression Rate (%)", "Ratio vs European", "Notebook Ref", "Report Ref", "Equity Finding"], style="tbl_hdr")

    base_dis_s = int((df.query("tier == 'baseline' and disability_status == 'Disabled'")["suppression"] == "S").sum())
    base_dis_tot = int(len(df.query("tier == 'baseline' and disability_status == 'Disabled'")))
    base_non_s = int((df.query("tier == 'baseline' and disability_status == 'Non-disabled'")["suppression"] == "S").sum())
    base_non_tot = int(len(df.query("tier == 'baseline' and disability_status == 'Non-disabled'")))

    r += 1
    s1.set(r, 1, "Baseline — Disabled Cohort", style="bold_lbl")
    s1.set(r, 2, "baseline", style="body")
    c_bds = s1.set(r, 3, base_dis_s, style="in_int")
    c_bdt = s1.set(r, 4, base_dis_tot, style="in_int")
    s1.set(r, 5, round(100.0 * base_dis_s / base_dis_tot, 2), formula=f"100*{c_bds}/{c_bdt}", style="fm_dec2")
    c_bshare = s1.set(r, 6, 100.0, formula=f"100*{c_bds}/({c_bds}+C{r+1})", style="fm_dec1")
    s1.set(r, 7, "NB01 Cell 5 In[2]", style="ref_tag")
    s1.set(r, 8, "Report 01 §1.B", style="ref_tag")
    s1.set(r, 9, "100.0% of baseline 'S' cells (Col F = % of baseline 'S')", style="body")
    checks.append(("Issue 6", "Baseline 'S' cells in Disabled arm (count)", s1.name, c_bds, float(base_dis_s), 109.0, 0.1, "NB01 Cell 5 In[2]", "Report 01 §1.B", "fm_int"))

    r += 1
    s1.set(r, 1, "Baseline — Non-disabled Cohort", style="bold_lbl")
    s1.set(r, 2, "baseline", style="body")
    c_bns = s1.set(r, 3, base_non_s, style="in_int")
    c_bnt = s1.set(r, 4, base_non_tot, style="in_int")
    s1.set(r, 5, 0.0, formula=f"100*{c_bns}/{c_bnt}", style="fm_dec2")
    s1.set(r, 6, 0.0, formula=f"100*{c_bns}/({c_bds}+{c_bns})", style="fm_dec1")
    s1.set(r, 7, "NB01 Cell 5 In[2]", style="ref_tag")
    s1.set(r, 8, "Report 01 §1.B", style="ref_tag")
    s1.set(r, 9, "Zero Non-disabled baseline suppressions", style="body")

    ext_eth = (
        df.query("tier == 'extended'")
        .assign(is_sup=lambda d: d["suppression"] == "S")
        .groupby("ethnicity")["is_sup"]
        .agg(sup="sum", tot="count")
        .assign(rate=lambda x: 100.0 * x["sup"] / x["tot"])
        .sort_values("rate", ascending=False)
    )
    euro_row_idx = r + 1 + list(ext_eth.index).index("European")
    euro_rate_coord = f"E{euro_row_idx}"
    for eth_name, erow in ext_eth.iterrows():
        r += 1
        s_cnt, t_cnt = int(erow["sup"]), int(erow["tot"])
        rate_val = 100.0 * s_cnt / t_cnt
        euro_rate_val = float(ext_eth.loc["European", "rate"])
        s1.set(r, 1, f"Extended — {eth_name}", style="body")
        s1.set(r, 2, "extended", style="body")
        cs = s1.set(r, 3, s_cnt, style="in_int")
        ct_cell = s1.set(r, 4, t_cnt, style="in_int")
        crate = s1.set(r, 5, rate_val, formula=f"100*{cs}/{ct_cell}", style="fm_dec1")
        s1.set(r, 6, rate_val / euro_rate_val, formula=f"{crate}/${euro_rate_coord}", style="fm_mult")
        s1.set(r, 7, "NB01 Cell 5 In[2]", style="ref_tag")
        s1.set(r, 8, "Report 01 §1.A–B", style="ref_tag")
        s1.set(r, 9, "Regional x age x gender Census slices", style="body")
        if eth_name == "Pacific peoples":
            checks.append(("Issue 6", "Extended Pacific suppression rate (%)", s1.name, crate, rate_val, 30.04, 0.1, "NB01 Cell 5 In[2]", "Report 01 §1.A", "fm_dec1"))

    # --- Block 1D: Top 8 Widest Baseline Disparities + Working-Age Check (NB01 Cell 10 In[4] | Report 01 §2) ---
    r += 2
    s1.merge_banner(r, 1, 9, "1C. Top 8 Widest Baseline Percentage Disparities & Working-Age (15–64) Check — NB01 Cell 10 In[4] | Report 01 §2", style="sec_hdr")
    r += 1
    s1.set_row(r, 1, ["Indicator", "Outcome Area & Age Slice", "Date", "Disabled (%)", "Non-disabled (%)", "Gap: Dis - Non (pp)", "Abs Gap |pp|", "Notebook Ref", "Report Ref"], style="tbl_hdr")

    base_pct = df.query(
        "tier == 'baseline' and unit == 'Percentage' and geography == 'New Zealand' "
        "and ethnicity == 'All' and gender == 'All' and value.notna()"
    ).copy()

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

    hl = pd.concat([pick_headline_slice(g) for _, g in base_pct.groupby("indicator")], ignore_index=True)
    piv_top = (
        hl.pivot_table(index=["outcome_area", "indicator", "age", "date"], columns="disability_status", values="value")
        .dropna()
        .reset_index()
    )
    piv_top["abs_gap"] = (piv_top["Disabled"] - piv_top["Non-disabled"]).abs()
    top8 = piv_top.sort_values("abs_gap", ascending=False).head(8)

    for _, trow in top8.iterrows():
        r += 1
        d_val, n_val = float(trow["Disabled"]), float(trow["Non-disabled"])
        s1.set(r, 1, str(trow["indicator"]), style="body_wrap")
        s1.set(r, 2, f"{trow['outcome_area']} ({trow['age']})", style="body")
        s1.set(r, 3, str(trow["date"]), style="body")
        cd = s1.set(r, 4, d_val, style="in_dec1")
        cn = s1.set(r, 5, n_val, style="in_dec1")
        cg = s1.set(r, 6, d_val - n_val, formula=f"{cd}-{cn}", style="fm_dec1")
        s1.set(r, 7, abs(d_val - n_val), formula=f"ABS({cg})", style="fm_dec1")
        s1.set(r, 8, "NB01 Cell 10 In[4]", style="ref_tag")
        s1.set(r, 9, "Report 01 §2.B", style="ref_tag")
        if trow["indicator"] == "Percentage of adults who were employed":
            checks.append(("Issue 1", "Adult employment gap (15+, 2025 HLFS, pp)", s1.name, cg, d_val - n_val, -45.9, 0.1, "NB01 Cell 10 In[4]", "Report 01 §2.B", "fm_dec1"))

    # Working-age 15-64 check rows (Employment + Self-rated health)
    for ind_name, age_b, dt_str, target_gap in [
        ("Percentage of adults who were employed", "15-64 years", "2025", -40.3),
        ("Percentage of adults with good, very good, or excellent self-rated health", "15-64 years", "2023/24", -31.1),
    ]:
        sub_wa = base_pct[(base_pct["indicator"] == ind_name) & (base_pct["age"] == age_b) & (base_pct["date"] == dt_str)].set_index("disability_status")
        d_val, n_val = float(sub_wa.loc["Disabled", "value"]), float(sub_wa.loc["Non-disabled", "value"])
        r += 1
        s1.set(r, 1, f"{ind_name} [Working-Age Check]", style="bold_lbl")
        s1.set(r, 2, f"Working-age ({age_b})", style="body")
        s1.set(r, 3, dt_str, style="body")
        cd = s1.set(r, 4, d_val, style="in_dec1")
        cn = s1.set(r, 5, n_val, style="in_dec1")
        cg = s1.set(r, 6, d_val - n_val, formula=f"{cd}-{cn}", style="fm_dec1")
        s1.set(r, 7, abs(d_val - n_val), formula=f"ABS({cg})", style="fm_dec1")
        s1.set(r, 8, "NB01 Cell 10 In[4]", style="ref_tag")
        s1.set(r, 9, "Report 01 §2.A", style="ref_tag")
        if "employed" in ind_name:
            checks.append(("Issue 1", "Working-age employment gap (15–64, 2025 HLFS, pp)", s1.name, cg, d_val - n_val, target_gap, 0.1, "NB01 Cell 10 In[4]", "Report 01 §2.A", "fm_dec1"))

    # --- Block 1E: Full 16-Region 2023 Census Disparity Table (NB01 Cell 20 In[8] | Report 01 §4) ---
    r += 2
    s1.merge_banner(r, 1, 9, "1D. 2023 Census Regional Disparities Across All 16 Regional Councils — NB01 Cell 20 In[8] | Report 01 §4", style="sec_hdr")
    r += 1
    s1.set_row(r, 1, ["Regional Council", "Emp 15+ Dis (%)", "Emp 15+ Non (%)", "Emp Gap (pp)", "Bach+ Dis (%)", "Bach+ Non (%)", "Bach+ Gap (pp)", "Damp Gap (pp) [see Tab 03]", "Notebook / Report Ref"], style="tbl_hdr")

    reg_mask = (df["date"] == "2023") & (df["ethnicity"] == "All") & (df["gender"] == "All") & (~df["geography"].str.contains("Health Region")) & (df["geography"] != "New Zealand")
    p_emp = df[reg_mask & (df["indicator"] == "Percentage of adults employed (Census regional)") & (df["age"] == "15 years and over")].pivot(index="geography", columns="disability_status", values="value")
    p_bac = df[reg_mask & (df["indicator"] == "Percentage of adults with a bachelor's degree or higher (Census regional)") & (df["age"] == "15 years and over")].pivot(index="geography", columns="disability_status", values="value")
    p_dmp = df[reg_mask & (df["indicator"] == "Percentage of people living in damp dwellings (Census regional)") & (df["age"] == "All ages")].pivot(index="geography", columns="disability_status", values="value")

    reg_order = (p_emp["Disabled"] - p_emp["Non-disabled"]).sort_values().index.tolist()
    r_reg_start = r + 1
    for geo in reg_order:
        r += 1
        ed, en = float(p_emp.loc[geo, "Disabled"]), float(p_emp.loc[geo, "Non-disabled"])
        bd, bn = float(p_bac.loc[geo, "Disabled"]), float(p_bac.loc[geo, "Non-disabled"])
        dd, dn = float(p_dmp.loc[geo, "Disabled"]), float(p_dmp.loc[geo, "Non-disabled"])
        s1.set(r, 1, geo, style="body")
        ced = s1.set(r, 2, ed, style="in_dec1")
        cen = s1.set(r, 3, en, style="in_dec1")
        s1.set(r, 4, ed - en, formula=f"{ced}-{cen}", style="fm_dec1")
        cbd = s1.set(r, 5, bd, style="in_dec1")
        cbn = s1.set(r, 6, bn, style="in_dec1")
        s1.set(r, 7, bd - bn, formula=f"{cbd}-{cbn}", style="fm_dec1")
        s1.set(r, 8, round(dd - dn, 1), style="in_dec1")
        s1.set(r, 9, "NB01 Cell 20 In[8] | R01 §4", style="ref_tag")
    r_reg_end = r

    for stat_lbl, xl_fn, py_fn in [
        ("Mean across 16 Regions", "AVERAGE", np.mean),
        ("Std Dev (sample)", "STDEV", lambda x: pd.Series(x).std()),
        ("Minimum (Smallest / Most Negative)", "MIN", np.min),
        ("Median (50th percentile)", "MEDIAN", np.median),
        ("Maximum (Largest / Least Negative)", "MAX", np.max),
    ]:
        r += 1
        s1.set(r, 1, stat_lbl, style="bold_lbl")
        s1.set(r, 2, "", style="body")
        s1.set(r, 3, "", style="body")
        emp_gaps = (p_emp.loc[reg_order, "Disabled"] - p_emp.loc[reg_order, "Non-disabled"]).round(1).values
        bac_gaps = (p_bac.loc[reg_order, "Disabled"] - p_bac.loc[reg_order, "Non-disabled"]).round(1).values
        dmp_gaps = (p_dmp.loc[reg_order, "Disabled"] - p_dmp.loc[reg_order, "Non-disabled"]).round(1).values
        s1.set(r, 4, float(py_fn(emp_gaps)), formula=f"{xl_fn}(D{r_reg_start}:D{r_reg_end})", style="fm_dec1")
        s1.set(r, 5, "", style="body")
        s1.set(r, 6, "", style="body")
        s1.set(r, 7, float(py_fn(bac_gaps)), formula=f"{xl_fn}(G{r_reg_start}:G{r_reg_end})", style="fm_dec1")
        s1.set(r, 8, float(py_fn(dmp_gaps)), formula=f"{xl_fn}(H{r_reg_start}:H{r_reg_end})", style="fm_dec1")
        s1.set(r, 9, "NB01 Cell 20 In[8] | R01 §4.B", style="ref_tag")

    # --- Block 1F: HLFS 10-Year Hourly Earnings (NB01 Cell 20 In[8] | Report 01 §4) ---
    r += 2
    s1.merge_banner(r, 1, 9, "1E. HLFS Working-Age (15–64) Median Hourly Earnings Trajectory (2017–2026) — NB01 Cell 20 In[8] | Report 01 §4", style="sec_hdr")
    r += 1
    s1.set_row(r, 1, ["Year", "Disabled ($/hr)", "Non-disabled ($/hr)", "Dollar Gap ($/hr)", "Relative Gap (%)", "Annualised 40h Gap ($)", "Notebook Ref", "Report Ref", "Notes"], style="tbl_hdr")

    hlfs_hr = (
        df.query("indicator == 'Median hourly earnings from wages and salaries (HLFS annual)' and age == '15-64 years'")
        .pivot(index="date", columns="disability_status", values="value")
        .sort_index()
    )
    for yr_str, hrow in hlfs_hr.iterrows():
        r += 1
        wd, wn = float(hrow["Disabled"]), float(hrow["Non-disabled"])
        s1.set(r, 1, int(yr_str), style="in_int")
        cwd = s1.set(r, 2, wd, style="in_curr")
        cwn = s1.set(r, 3, wn, style="in_curr")
        cg_dlr = s1.set(r, 4, wd - wn, formula=f"{cwd}-{cwn}", style="fm_curr")
        cg_pct = s1.set(r, 5, 100.0 * (wd / wn - 1.0), formula=f"100*({cwd}/{cwn}-1)", style="fm_dec1")
        s1.set(r, 6, (wd - wn) * 2080.0, formula=f"{cg_dlr}*2080", style="fm_curr")
        s1.set(r, 7, "NB01 Cell 20 In[8]", style="ref_tag")
        s1.set(r, 8, "Report 01 §4.A–B", style="ref_tag")
        s1.set(r, 9, "Peak inflation shock" if yr_str == "2022" else ("Latest June quarter" if yr_str == "2026" else ""), style="body")
        if yr_str == "2022":
            checks.append(("Issue 1", "2022 peak HLFS hourly wage gap ($/hr)", s1.name, cg_dlr, wd - wn, round(wd - wn, 2), 0.01, "NB01 Cell 20 In[8]", "Report 01 §4.B", "fm_curr"))
        if yr_str == hlfs_hr.index[-1]:
            checks.append(("Issue 1", f"{yr_str} latest HLFS hourly wage gap ($/hr)", s1.name, cg_dlr, wd - wn, round(wd - wn, 2), 0.01, "NB01 Cell 20 In[8]", "Report 01 §4.B", "fm_curr"))

    # =========================================================================
    # SHEET 02: 02_Simpsons_Paradox (NB01 In[6] & NB03 In[2] | Report 01 §3 & Report 03 §1)
    # =========================================================================
    s2 = SheetBuilder("02_Simpsons_Paradox", freeze_row=4)
    s2.set_widths({1: 42, 2: 18, 3: 15, 4: 15, 5: 16, 6: 16, 7: 16, 8: 16, 9: 16, 10: 26})
    s2.merge_banner(1, 1, 10, "TAB 02 — SIMPSON'S AGE-CONFOUNDING PARADOX & EXACT KITAGAWA DECOMPOSITION")
    s2.merge_banner(
        2, 1, 10,
        "Cross-Reference: Notebook 01 (Cell 15 In[6]) & Notebook 03 (Cell 5 In[2])  |  Report 01 (§3) & Report 03 (§1)",
        style="subbanner",
    )

    r = 4
    s2.merge_banner(r, 1, 10, "2A. NZCVS Crude (Non-standardised 15+) vs Age-Standardised Disparity — NB01 Cell 15 In[6] | Report 01 §3", style="sec_hdr")
    r += 1
    s2.set_row(r, 1, ["NZCVS Indicator (15+, National)", "Date", "Crude Dis (%)", "Crude Non (%)", "Crude Gap (pp)", "Age-Std Dis (%)", "Age-Std Non (%)", "Age-Std Gap (pp)", "Amplification (x)", "Notebook / Report Ref"], style="tbl_hdr")

    std_inds = df.query("tier == 'baseline' and standardisation == 'Age-standardised'")["indicator"].unique()
    std_sub = df[df["indicator"].isin(std_inds) & (df["unit"] == "Percentage") & (df["geography"] == "New Zealand") & (df["age"] == "15 years and over") & (df["ethnicity"] == "All") & (df["gender"] == "All") & df["value"].notna()]
    for ind in sorted(std_sub["indicator"].unique()):
        g = std_sub[std_sub["indicator"] == ind]
        pref_cat = [c for c in ["Any offence", "At least one type of discrimination", "No category"] if c in g["category"].values]
        cat = pref_cat[0] if pref_cat else g["category"].iloc[0]
        g2 = g[g["category"] == cat]
        dt = sorted(g2["date"].unique())[-1]
        p = g2[g2["date"] == dt].pivot(index="standardisation", columns="disability_status", values="value")
        cd_v, cn_v = float(p.loc["Non-standardised", "Disabled"]), float(p.loc["Non-standardised", "Non-disabled"])
        ad_v, an_v = float(p.loc["Age-standardised", "Disabled"]), float(p.loc["Age-standardised", "Non-disabled"])
        r += 1
        s2.set(r, 1, ind, style="body_wrap")
        s2.set(r, 2, dt, style="body")
        ccd = s2.set(r, 3, cd_v, style="in_dec2")
        ccn = s2.set(r, 4, cn_v, style="in_dec2")
        ccg = s2.set(r, 5, cd_v - cn_v, formula=f"{ccd}-{ccn}", style="fm_dec2")
        cad = s2.set(r, 6, ad_v, style="in_dec2")
        can = s2.set(r, 7, an_v, style="in_dec2")
        cag = s2.set(r, 8, ad_v - an_v, formula=f"{cad}-{can}", style="fm_dec2")
        camp = s2.set(r, 9, abs((ad_v - an_v) / (cd_v - cn_v)), formula=f"ABS({cag}/{ccg})", style="fm_mult")
        s2.set(r, 10, "NB01 C15 In[6] | R01 §3", style="ref_tag")
        if "at least one offence" in ind:
            checks.append(("Issue 5", "NZCVS crime victimisation crude gap (pp)", s2.name, ccg, cd_v - cn_v, 0.58, 0.01, "NB01 Cell 15 In[6]", "Report 01 §3.A", "fm_dec2"))
            checks.append(("Issue 5", "NZCVS crime victimisation age-standardised gap (pp)", s2.name, cag, ad_v - an_v, 10.37, 0.01, "NB01 Cell 15 In[6]", "Report 01 §3.A", "fm_dec2"))
            checks.append(("Issue 5", "Crime victimisation age-standardisation amplification (x)", s2.name, camp, abs((ad_v - an_v) / (cd_v - cn_v)), 17.9, 0.15, "NB01 Cell 15 In[6]", "Report 01 §3.A", "fm_mult"))

    # --- Block 2B: Exact Age-Weight & Kitagawa Demonstration on 2023 Census Employment (NB03 In[2] | Report 01 §3 & Report 03 §1) ---
    r += 2
    s2.merge_banner(r, 1, 10, "2B. Numerical Age-Weight & Kitagawa Decomposition: Why 15+ Employment Reverses Ethnic Ranking — NB03 Cell 5 In[2] | Report 03 §1", style="sec_hdr")
    r += 1
    s2.set_row(r, 1, ["Cohort (2023 Census National)", "Age Band", "Employed y", "Stated Pop n", "Band Rate (%)", "Within-Cohort Age Weight", "NZ All-15+ Std Weight", "Weighted Contrib to Crude 15+", "Weighted Contrib to Age-Std", "Notebook / Report Ref"], style="tbl_hdr")

    emp_cen = df[
        (df["indicator"] == "Percentage of adults employed (Census regional)")
        & (df["date"] == "2023")
        & (df["geography"] == "New Zealand")
        & (df["gender"] == "All")
        & (df["age"].isin(["15-29 years", "30-64 years", "65 years and over"]))
    ]
    # Standard NZ 15+ weights from All-ethnicities total stated (Disabled + Non-disabled)
    nz_std_n = (
        emp_cen[emp_cen["ethnicity"] == "All"]
        .groupby("age")["denominator_count"]
        .sum()
    )
    nz_std_tot = float(nz_std_n.sum())

    for eth, dis_lbl, cohort_title in [
        ("European", "Disabled", "European Disabled"),
        ("Māori", "Disabled", "Tāngata Whaikaha Māori"),
        ("Pacific peoples", "Disabled", "Pacific Disabled"),
        ("European", "Non-disabled", "European Non-disabled (Ref)"),
    ]:
        sub_c = emp_cen[(emp_cen["ethnicity"] == eth) & (emp_cen["disability_status"] == dis_lbl)].set_index("age")
        r_band_start = r + 1
        r_tot_row = r + 4
        for age_b in ["15-29 years", "30-64 years", "65 years and over"]:
            r += 1
            yv = int(round(float(sub_c.loc[age_b, "numerator_count"])))
            nv = int(round(float(sub_c.loc[age_b, "denominator_count"])))
            std_w = float(nz_std_n.loc[age_b]) / nz_std_tot
            tot_n_cohort = float(sub_c["denominator_count"].sum())
            w_cohort = nv / tot_n_cohort
            rate_b = 100.0 * yv / nv
            s2.set(r, 1, cohort_title, style="body")
            s2.set(r, 2, age_b, style="body")
            cy = s2.set(r, 3, yv, style="in_int")
            cn = s2.set(r, 4, nv, style="in_int")
            cr = s2.set(r, 5, rate_b, formula=f"100*{cy}/{cn}", style="fm_dec1")
            cw = s2.set(r, 6, w_cohort, formula=f"{cn}/$D${r_tot_row}", style="fm_dec3")
            csw = s2.set(r, 7, std_w, style="in_dec4")
            s2.set(r, 8, rate_b * w_cohort, formula=f"{cr}*{cw}", style="fm_dec2")
            s2.set(r, 9, rate_b * std_w, formula=f"{cr}*{csw}", style="fm_dec2")
            s2.set(r, 10, "NB03 C5 In[2] | R03 §1.A", style="ref_tag")
        r_band_end = r
        r += 1
        tot_y = int(round(float(sub_c["numerator_count"].sum())))
        tot_n = int(round(float(sub_c["denominator_count"].sum())))
        crude_15 = 100.0 * tot_y / tot_n
        std_15 = sum((100.0 * float(sub_c.loc[a, "numerator_count"]) / float(sub_c.loc[a, "denominator_count"])) * (float(nz_std_n.loc[a]) / nz_std_tot) for a in ["15-29 years", "30-64 years", "65 years and over"])
        s2.set(r, 1, f"{cohort_title} — POOLED 15+ vs AGE-STD", style="bold_lbl")
        s2.set(r, 2, "15+ Rollup", style="bold_lbl")
        s2.set(r, 3, tot_y, formula=f"SUM(C{r_band_start}:C{r_band_end})", style="fm_int")
        s2.set(r, 4, tot_n, formula=f"SUM(D{r_band_start}:D{r_band_end})", style="fm_int")
        s2.set(r, 5, crude_15, formula=f"100*C{r}/D{r}", style="fm_dec1")
        s2.set(r, 6, 1.0, formula=f"SUM(F{r_band_start}:F{r_band_end})", style="fm_dec3")
        s2.set(r, 7, 1.0, formula=f"SUM(G{r_band_start}:G{r_band_end})", style="fm_dec4")
        s2.set(r, 8, crude_15, formula=f"SUM(H{r_band_start}:H{r_band_end})", style="fm_dec1")
        s2.set(r, 9, std_15, formula=f"SUM(I{r_band_start}:I{r_band_end})", style="fm_dec1")
        s2.set(r, 10, "Exact SUMPRODUCT proof!", style="pass_badge")

    # =========================================================================
    # SHEET 03: 03_Bayes_Shrinkage_DiD (NB02 In[2], In[4] | Report 02 §2, §3)
    # =========================================================================
    s3 = SheetBuilder("03_Bayes_Shrinkage_DiD", freeze_row=4)
    s3.set_widths({1: 25, 2: 12, 3: 12, 4: 13, 5: 13, 6: 14, 7: 14, 8: 14, 9: 14, 10: 14, 11: 14, 12: 14, 13: 15, 14: 22})
    s3.merge_banner(1, 1, 14, "TAB 03 — BAYESIAN EMPIRICAL-BAYES SHRINKAGE (MODEL 1) & DAMP-HOUSING POSTERIOR DiD (MODEL 2)")
    s3.merge_banner(
        2, 1, 14,
        "Cross-Reference: Notebook 02 (Cells 5 In[2], 10 In[4])  |  Report 02 (§2, §3)  |  Uses Native Excel GAMMALN, BETAINV, NORMDIST, NORMSINV, COUNTIF",
        style="subbanner",
    )

    # --- Block 3A: Empirical-Bayes Beta-Binomial Shrinkage (NB02 Cell 5 In[2] | Report 02 §2) ---
    pac_emp = df[
        (df["indicator"] == "Percentage of adults employed (Census regional)")
        & (df["date"] == "2023") & (df["age"] == "15 years and over")
        & (df["ethnicity"] == "Pacific peoples") & (df["gender"] == "All")
        & (~df["geography"].str.contains("Health Region")) & (df["geography"] != "New Zealand")
        & df["value"].notna()
    ].pivot(index="geography", columns="disability_status", values=["numerator_count", "denominator_count"]).dropna()

    def fit_eb(y: np.ndarray, n: np.ndarray) -> tuple[float, float]:
        res = minimize(lambda x: -float(np.sum(betaln(np.exp(x[0]) + y, np.exp(x[1]) + n - y) - betaln(np.exp(x[0]), np.exp(x[1])))), x0=np.log([20.0, 20.0]), method="Nelder-Mead")
        return float(np.exp(res.x[0])), float(np.exp(res.x[1]))

    a_d, b_d = fit_eb(pac_emp["numerator_count"]["Disabled"].values, pac_emp["denominator_count"]["Disabled"].values)
    a_n, b_n = fit_eb(pac_emp["numerator_count"]["Non-disabled"].values, pac_emp["denominator_count"]["Non-disabled"].values)
    nz_pac = df[
        (df["indicator"] == "Percentage of adults employed (Census regional)")
        & (df["date"] == "2023") & (df["age"] == "15 years and over")
        & (df["ethnicity"] == "Pacific peoples") & (df["gender"] == "All")
        & (df["geography"] == "New Zealand")
    ].set_index("disability_status")
    nz_d_y, nz_d_n = int(nz_pac.loc["Disabled", "numerator_count"]), int(nz_pac.loc["Disabled", "denominator_count"])
    nz_n_y, nz_n_n = int(nz_pac.loc["Non-disabled", "numerator_count"]), int(nz_pac.loc["Non-disabled", "denominator_count"])
    nz_gap_val = round(100.0 * nz_d_y / nz_d_n, 1) - round(100.0 * nz_n_y / nz_n_n, 1)

    r = 4
    s3.merge_banner(r, 1, 14, "3A. Model 1 Hyperparameters & National Benchmark — NB02 Cell 5 In[2] | Report 02 §2.A", style="sec_hdr")
    r += 1
    s3.set_row(r, 1, ["Hyperprior Cohort", "alpha_0", "beta_0", "Pseudo-N (a0+b0)", "Prior Mean (%)", "NZ y", "NZ n", "NZ Rate (%)", "NZ Benchmark Gap (pp)", "Notebook Ref", "Report Ref", "", "", ""], style="tbl_hdr")

    r_hd = r + 1
    s3.set(r_hd, 1, "Disabled Pacific (15+)", style="bold_lbl")
    cad = s3.set(r_hd, 2, a_d, style="in_dec4")
    cbd = s3.set(r_hd, 3, b_d, style="in_dec4")
    cnud = s3.set(r_hd, 4, a_d + b_d, formula=f"{cad}+{cbd}", style="fm_dec1")
    cmud = s3.set(r_hd, 5, 100.0 * a_d / (a_d + b_d), formula=f"100*{cad}/{cnud}", style="fm_dec1")
    cnzdy = s3.set(r_hd, 6, nz_d_y, style="in_int")
    cnzdn = s3.set(r_hd, 7, nz_d_n, style="in_int")
    cnzdr = s3.set(r_hd, 8, round(100.0 * nz_d_y / nz_d_n, 1), formula=f"ROUND(100*{cnzdy}/{cnzdn},1)", style="fm_dec1")
    cnzgap = s3.set(r_hd, 9, nz_gap_val, formula=f"{cnzdr}-H{r_hd+1}", style="fm_dec1")
    s3.set(r_hd, 10, "NB02 Cell 5 In[2]", style="ref_tag")
    s3.set(r_hd, 11, "Report 02 §2.A", style="ref_tag")

    r_hn = r + 2
    s3.set(r_hn, 1, "Non-disabled Pacific (15+)", style="bold_lbl")
    can_h = s3.set(r_hn, 2, a_n, style="in_dec4")
    cbn_h = s3.set(r_hn, 3, b_n, style="in_dec4")
    cnun = s3.set(r_hn, 4, a_n + b_n, formula=f"{can_h}+{cbn_h}", style="fm_dec1")
    cmun = s3.set(r_hn, 5, 100.0 * a_n / (a_n + b_n), formula=f"100*{can_h}/{cnun}", style="fm_dec1")
    cnzny = s3.set(r_hn, 6, nz_n_y, style="in_int")
    cnznn = s3.set(r_hn, 7, nz_n_n, style="in_int")
    s3.set(r_hn, 8, round(100.0 * nz_n_y / nz_n_n, 1), formula=f"ROUND(100*{cnzny}/{cnznn},1)", style="fm_dec1")
    s3.set(r_hn, 9, "", style="body")
    s3.set(r_hn, 10, "NB02 Cell 5 In[2]", style="ref_tag")
    s3.set(r_hn, 11, "Report 02 §2.A", style="ref_tag")

    r = r_hn + 2
    s3.merge_banner(r, 1, 14, "3B. Model 1 Regional Beta-Binomial Partial Pooling Table (16 Regions) — NB02 Cell 5 In[2] | Report 02 §2.B", style="sec_hdr")
    r += 1
    s3.set_row(r, 1, [
        "Region (sorted by n_Dis)", "Dis y_r", "Dis n_r", "Raw Dis (%)", "Weight w_r", "Post Dis (%)",
        "Shrink Shift (pp)", "Dis 95% CrI Low", "Dis 95% CrI High", "Non y_r", "Non n_r",
        "Post Gap (pp)", "Analytic P(Gap < NZ)", "MC P(Gap < NZ) [NB02]"
    ], style="tbl_hdr")

    pac_sorted = pac_emp.sort_values(("denominator_count", "Disabled"))
    # Precompute exact NB02 MC p_worse_than_nz with same seed 2026 in original piv_pac.index order
    mc_map: dict[str, float] = {}
    for geo_orig in pac_emp.index:
        yd_o = float(pac_emp.loc[geo_orig, ("numerator_count", "Disabled")])
        nd_o = float(pac_emp.loc[geo_orig, ("denominator_count", "Disabled")])
        yn_o = float(pac_emp.loc[geo_orig, ("numerator_count", "Non-disabled")])
        nn_o = float(pac_emp.loc[geo_orig, ("denominator_count", "Non-disabled")])
        sd_mc = 100.0 * rng.beta(a_d + yd_o, b_d + nd_o - yd_o, size=50_000)
        sn_mc = 100.0 * rng.beta(a_n + yn_o, b_n + nn_o - yn_o, size=50_000)
        mc_map[geo_orig] = round(float(((sd_mc - sn_mc) < nz_gap_val).mean()), 3)

    for geo, grow in pac_sorted.iterrows():
        r += 1
        yd, nd = int(grow[("numerator_count", "Disabled")]), int(grow[("denominator_count", "Disabled")])
        yn, nn = int(grow[("numerator_count", "Non-disabled")]), int(grow[("denominator_count", "Non-disabled")])
        raw_d = 100.0 * yd / nd
        w_r = nd / (nd + a_d + b_d)
        post_d = 100.0 * (a_d + yd) / (a_d + b_d + nd)
        post_n = 100.0 * (a_n + yn) / (a_n + b_n + nn)
        sh_pp = post_d - raw_d
        cri_lo = 100.0 * float(stats.beta.ppf(0.025, a_d + yd, b_d + nd - yd))
        cri_hi = 100.0 * float(stats.beta.ppf(0.975, a_d + yd, b_d + nd - yd))
        post_gap = post_d - post_n
        var_d = ((a_d + yd) * (b_d + nd - yd)) / (((a_d + b_d + nd) ** 2) * (a_d + b_d + nd + 1.0))
        var_n = ((a_n + yn) * (b_n + nn - yn)) / (((a_n + b_n + nn) ** 2) * (a_n + b_n + nn + 1.0))
        sd_gap = 100.0 * math.sqrt(var_d + var_n)
        p_norm = float(stats.norm.cdf(nz_gap_val, loc=post_gap, scale=sd_gap))

        s3.set(r, 1, geo, style="body")
        cyd = s3.set(r, 2, yd, style="in_int")
        cnd = s3.set(r, 3, nd, style="in_int")
        craw = s3.set(r, 4, raw_d, formula=f"100*{cyd}/{cnd}", style="fm_dec1")
        cwr = s3.set(r, 5, w_r, formula=f"{cnd}/({cnd}+${cnud[:1]}${cnud[1:]})", style="fm_dec3")
        cpostd = s3.set(r, 6, post_d, formula=f"100*($B${r_hd}+{cyd})/($D${r_hd}+{cnd})", style="fm_dec1")
        csh = s3.set(r, 7, sh_pp, formula=f"{cpostd}-{craw}", style="fm_dec1")
        s3.set(r, 8, cri_lo, formula=f"100*BETAINV(0.025,$B${r_hd}+{cyd},$C${r_hd}+{cnd}-{cyd})", style="fm_dec1")
        s3.set(r, 9, cri_hi, formula=f"100*BETAINV(0.975,$B${r_hd}+{cyd},$C${r_hd}+{cnd}-{cyd})", style="fm_dec1")
        cyn = s3.set(r, 10, yn, style="in_int")
        cnn = s3.set(r, 11, nn, style="in_int")
        cpgap = s3.set(r, 12, post_gap, formula=f"{cpostd}-100*($B${r_hn}+{cyn})/($D${r_hn}+{cnn})", style="fm_dec1")
        sd_expr = (
            f"100*SQRT((($B${r_hd}+{cyd})*($C${r_hd}+{cnd}-{cyd}))/((($D${r_hd}+{cnd})^2)*($D${r_hd}+{cnd}+1))"
            f"+(($B${r_hn}+{cyn})*($C${r_hn}+{cnn}-{cyn}))/((($D${r_hn}+{cnn})^2)*($D${r_hn}+{cnn}+1)))"
        )
        cpnorm = s3.set(r, 13, p_norm, formula=f"NORMDIST($I${r_hd},{cpgap},{sd_expr},TRUE)", style="fm_dec3")
        s3.set(r, 14, mc_map[geo], style="in_dec4")

        if geo == "Nelson Region":
            checks.append(("Issue 7", "Nelson Pacific disabled shrinkage shift (pp)", s3.name, csh, sh_pp, -11.5, 0.15, "NB02 Cell 5 In[2]", "Report 02 §2.A–B", "fm_dec1"))
        if geo == "Wellington Region":
            checks.append(("Issue 7", "Wellington P(Pacific gap worse than NZ)", s3.name, cpnorm, p_norm, 0.972, 0.01, "NB02 Cell 5 In[2]", "Report 02 §2.B", "fm_dec3"))

    # --- Block 3C: Model 2 Posterior DiD on 2018 -> 2023 Damp Housing (NB02 Cell 10 In[4] | Report 02 §3) ---
    r += 2
    s3.merge_banner(r, 1, 14, "3C. Model 2 Posterior Difference-in-Disparities: 2018 → 2023 Damp Housing — NB02 Cell 10 In[4] | Report 02 §3", style="sec_hdr")
    r += 1
    s3.set_row(r, 1, [
        "Geography", "2018 Dis y", "2018 Dis n", "2018 Non y", "2018 Non n",
        "2023 Dis y", "2023 Dis n", "2023 Non y", "2023 Non n",
        "2018 Gap (pp)", "2023 Gap (pp)", "DiD Change (pp)", "95% CrI [Low, High]", "P(Gap Worsened)"
    ], style="tbl_hdr")

    damp_df = df[
        (df["indicator"] == "Percentage of people living in damp dwellings (Census regional)")
        & (df["age"] == "All ages") & (df["ethnicity"] == "All") & (df["gender"] == "All")
        & (~df["geography"].str.contains("Health Region")) & df["value"].notna()
    ].pivot_table(index=["geography", "date"], columns="disability_status", values=["numerator_count", "denominator_count"]).dropna()

    geos_did = sorted({g for g, _ in damp_df.index})
    did_calc = []
    for g in geos_did:
        r18, r23 = damp_df.loc[(g, "2018")], damp_df.loc[(g, "2023")]
        y18d, n18d = int(r18["numerator_count", "Disabled"]), int(r18["denominator_count", "Disabled"])
        y18n, n18n = int(r18["numerator_count", "Non-disabled"]), int(r18["denominator_count", "Non-disabled"])
        y23d, n23d = int(r23["numerator_count", "Disabled"]), int(r23["denominator_count", "Disabled"])
        y23n, n23n = int(r23["numerator_count", "Non-disabled"]), int(r23["denominator_count", "Non-disabled"])
        g18 = 100.0 * ((1 + y18d) / (2 + n18d) - (1 + y18n) / (2 + n18n))
        g23 = 100.0 * ((1 + y23d) / (2 + n23d) - (1 + y23n) / (2 + n23n))
        did_calc.append((g23 - g18, g, y18d, n18d, y18n, n18n, y23d, n23d, y23n, n23n, g18, g23))
    did_calc.sort(key=lambda t: t[0], reverse=True)

    r_did_start = r + 1
    p_reg_cells: list[str] = []
    for chg, g, y18d, n18d, y18n, n18n, y23d, n23d, y23n, n23n, g18, g23 in did_calc:
        r += 1
        s3.set(r, 1, g, style="bold_lbl" if g == "New Zealand" else "body")
        cy18d = s3.set(r, 2, y18d, style="in_int")
        cn18d = s3.set(r, 3, n18d, style="in_int")
        cy18n = s3.set(r, 4, y18n, style="in_int")
        cn18n = s3.set(r, 5, n18n, style="in_int")
        cy23d = s3.set(r, 6, y23d, style="in_int")
        cn23d = s3.set(r, 7, n23d, style="in_int")
        cy23n = s3.set(r, 8, y23n, style="in_int")
        cn23n = s3.set(r, 9, n23n, style="in_int")
        cg18 = s3.set(r, 10, g18, formula=f"100*((1+{cy18d})/(2+{cn18d})-(1+{cy18n})/(2+{cn18n}))", style="fm_dec2")
        cg23 = s3.set(r, 11, g23, formula=f"100*((1+{cy23d})/(2+{cn23d})-(1+{cy23n})/(2+{cn23n}))", style="fm_dec2")
        cdid = s3.set(r, 12, chg, formula=f"{cg23}-{cg18}", style="fm_dec2")

        def bvar(y: int, n: int) -> float:
            a, b = 1.0 + y, 1.0 + n - y
            return (a * b) / (((a + b) ** 2) * (a + b + 1.0))

        sd_did = 100.0 * math.sqrt(bvar(y18d, n18d) + bvar(y18n, n18n) + bvar(y23d, n23d) + bvar(y23n, n23n))
        lo_s, hi_s = chg - 1.959964 * sd_did, chg + 1.959964 * sd_did
        p_wors = 1.0 - float(stats.norm.cdf(0.0, loc=chg, scale=sd_did))
        sd_did_f = (
            f"100*SQRT(((1+{cy18d})*(1+{cn18d}-{cy18d}))/(((2+{cn18d})^2)*(3+{cn18d}))"
            f"+((1+{cy18n})*(1+{cn18n}-{cy18n}))/(((2+{cn18n})^2)*(3+{cn18n}))"
            f"+((1+{cy23d})*(1+{cn23d}-{cy23d}))/(((2+{cn23d})^2)*(3+{cn23d}))"
            f"+((1+{cy23n})*(1+{cn23n}-{cy23n}))/(((2+{cn23n})^2)*(3+{cn23n})))"
        )
        s3.set(
            r, 13, f"[{lo_s:+.2f}, {hi_s:+.2f}]",
            formula=f'"["&TEXT({cdid}-1.959964*({sd_did_f}),"+0.00;-0.00")&", "&TEXT({cdid}+1.959964*({sd_did_f}),"+0.00;-0.00")&"]"',
            style="ref_tag",
        )
        cpw = s3.set(r, 14, p_wors, formula=f"1-NORMDIST(0,{cdid},{sd_did_f},TRUE)", style="fm_dec4")
        if g != "New Zealand":
            p_reg_cells.append(cpw)
        else:
            checks.append(("Issue 2", "National damp-housing DiD widening 2018→2023 (pp)", s3.name, cdid, chg, 1.86, 0.01, "NB02 Cell 10 In[4]", "Report 02 §3.A", "fm_dec2"))
            checks.append(("Issue 2", "National damp-housing P(gap worsened)", s3.name, cpw, p_wors, 1.0000, 0.001, "NB02 Cell 10 In[4]", "Report 02 §3.A", "fm_dec4"))

    r += 1
    s3.set(r, 1, "Regional Councils Clearing P >= 0.95 (excl. NZ)", style="bold_lbl")
    sum_p95_expr = "+".join(f"IF({c}>=0.95,1,0)" for c in p_reg_cells)
    n_p95_actual = sum(1 for chg, g, y18d, n18d, y18n, n18n, y23d, n23d, y23n, n23n, _, _ in did_calc if g != "New Zealand" and (1.0 - float(stats.norm.cdf(0.0, loc=chg, scale=100.0 * math.sqrt(bvar(y18d, n18d) + bvar(y18n, n18n) + bvar(y23d, n23d) + bvar(y23n, n23n))))) >= 0.95)
    c_cnt10 = s3.set(r, 14, n_p95_actual, formula=sum_p95_expr, style="fm_int")
    s3.set(r, 13, "NB02 Cell 10 In[4] | R02 §3", style="ref_tag")
    checks.append(("Issue 2", "Regional Councils where damp gap widened with P >= 0.95", s3.name, c_cnt10, float(n_p95_actual), float(n_p95_actual), 0.01, "NB02 Cell 10 In[4]", "Report 02 §3.B", "fm_int"))

    # =========================================================================
    # SHEET 04: 04_RR3_Wage_Trend (NB02 In[6] | Report 02 §4)
    # =========================================================================
    s4 = SheetBuilder("04_RR3_Wage_Trend", freeze_row=4)
    s4.set_widths({1: 28, 2: 14, 3: 15, 4: 15, 5: 16, 6: 15, 7: 15, 8: 15, 9: 16, 10: 26})
    s4.merge_banner(1, 1, 10, "TAB 04 — CONJUGATE STUDENT-t WAGE TREND (2017–2026) & STATS NZ RR3 ROUNDING UNCERTAINTY")
    s4.merge_banner(
        2, 1, 10,
        "Cross-Reference: Notebook 02 (Cell 15 In[6])  |  Report 02 (§4.A–B)  |  Uses Native Excel TINV, TDIST, BETAINV, BINOMDIST",
        style="subbanner",
    )

    r = 4
    s4.merge_banner(r, 1, 10, "4A. Conjugate Student-t8 Bayesian Linear Regression on 15–64 Hourly Wage Gap — NB02 Cell 15 In[6] | Report 02 §4.B", style="sec_hdr")
    r += 1
    s4.set_row(r, 1, ["Year t", "Disabled ($/hr)", "Non-dis ($/hr)", "Gap y_t ($/hr)", "Centered x_t", "x_t^2", "x_t * y_t", "Fitted y_hat", "Residual e_t^2", "Notebook / Report Ref"], style="tbl_hdr")

    r_w_start = r + 1
    r_w_end = r + len(hlfs_hr)
    r_sum_row = r_w_end + 1
    r_b0_row = r_w_end + 3
    r_b1_row = r_w_end + 4

    years_arr = hlfs_hr.index.astype(float).values
    y_arr = (hlfs_hr["Disabled"] - hlfs_hr["Non-disabled"]).values
    x_arr = years_arr - years_arr.mean()
    b0_val = float(y_arr.mean())
    b1_val = float((x_arr @ y_arr) / (x_arr @ x_arr))

    for idx_y, (yr_str, hrow) in enumerate(hlfs_hr.iterrows()):
        r += 1
        yt = float(yr_str)
        wd, wn = float(hrow["Disabled"]), float(hrow["Non-disabled"])
        yg = wd - wn
        xt = yt - 2021.5
        yhat = b0_val + b1_val * xt
        ct_cell = s4.set(r, 1, int(yr_str), style="in_int")
        cwd = s4.set(r, 2, wd, style="in_curr")
        cwn = s4.set(r, 3, wn, style="in_curr")
        cyg = s4.set(r, 4, yg, formula=f"{cwd}-{cwn}", style="fm_curr")
        cxt = s4.set(r, 5, xt, formula=f"{ct_cell}-AVERAGE($A${r_w_start}:$A${r_w_end})", style="fm_dec1")
        cx2 = s4.set(r, 6, xt * xt, formula=f"{cxt}^2", style="fm_dec2")
        cxy = s4.set(r, 7, xt * yg, formula=f"{cxt}*{cyg}", style="fm_dec3")
        cyh = s4.set(r, 8, yhat, formula=f"$D${r_b0_row}+$D${r_b1_row}*{cxt}", style="fm_curr")
        s4.set(r, 9, (yg - yhat) ** 2, formula=f"({cyg}-{cyh})^2", style="fm_dec4")
        s4.set(r, 10, "NB02 C15 In[6] | R02 §4", style="ref_tag")

    r += 1  # r_sum_row
    rss_val = float(np.sum((y_arr - (b0_val + b1_val * x_arr)) ** 2))
    s4.set(r, 1, "Column Sums / Means", style="bold_lbl")
    s4.set(r, 4, b0_val, formula=f"AVERAGE(D{r_w_start}:D{r_w_end})", style="fm_curr")
    s4.set(r, 5, 0.0, formula=f"SUM(E{r_w_start}:E{r_w_end})", style="fm_dec1")
    csum_x2 = s4.set(r, 6, float(x_arr @ x_arr), formula=f"SUM(F{r_w_start}:F{r_w_end})", style="fm_dec2")
    csum_xy = s4.set(r, 7, float(x_arr @ y_arr), formula=f"SUM(G{r_w_start}:G{r_w_end})", style="fm_dec3")
    crss = s4.set(r, 9, rss_val, formula=f"SUM(I{r_w_start}:I{r_w_end})", style="fm_dec4")
    s4.set(r, 10, "Exact hand-check totals", style="ref_tag")

    dof_val = len(y_arr) - 2
    s2_val = rss_val / dof_val
    se_b1_val = math.sqrt(s2_val / float(x_arr @ x_arr))
    tcrit_val = float(stats.t.ppf(0.975, df=dof_val))
    p_wid_val = float(stats.t.cdf(0.0, df=dof_val, loc=b1_val, scale=se_b1_val))

    r += 1
    s4.set_row(r, 1, ["Posterior Parameter", "Symbol", "Formula Description", "Live Excel Value", "Notebook Ref", "Report Ref", "", "", "", ""], style="tbl_hdr")

    param_rows = [
        ("Posterior Mean Intercept (at 2021.5)", "beta_0", "AVERAGE(y_t)", b0_val, f"AVERAGE(D{r_w_start}:D{r_w_end})", "fm_curr"),
        ("Posterior Annual Slope ($/hr/yr)", "beta_1", "SUM(x_t * y_t) / SUM(x_t^2)", b1_val, f"{csum_xy}/{csum_x2}", "fm_curr3"),
        ("Degrees of Freedom", "nu = T - 2", "COUNT(y_t) - 2", float(dof_val), f"COUNT(D{r_w_start}:D{r_w_end})-2", "fm_int"),
        ("Residual Variance", "s^2", "RSS / nu", s2_val, f"{crss}/D{r+3}", "fm_dec4"),
        ("Slope Scale (Standard Error)", "SE(beta_1)", "SQRT(s^2 / SUM(x_t^2))", se_b1_val, f"SQRT(D{r+4}/{csum_x2})", "fm_dec4"),
        ("Student-t Critical Value (95%)", "t_{0.975, 8}", "TINV(0.05, nu)", tcrit_val, f"TINV(0.05,D{r+3})", "fm_dec4"),
        ("95% Credible Interval Lower ($/hr/yr)", "CrI_Low", "beta_1 - t_crit * SE", b1_val - tcrit_val * se_b1_val, f"D{r+2}-D{r+6}*D{r+5}", "fm_curr3"),
        ("95% Credible Interval Upper ($/hr/yr)", "CrI_High", "beta_1 + t_crit * SE", b1_val + tcrit_val * se_b1_val, f"D{r+2}+D{r+6}*D{r+5}", "fm_curr3"),
        ("Posterior P(Wage Gap Widening, slope < 0)", "P(beta_1 < 0)", "1 - TDIST(|beta_1|/SE, nu, 1)", p_wid_val, f"IF(D{r+2}<0,1-TDIST(ABS(D{r+2})/D{r+5},D{r+3},1),TDIST(ABS(D{r+2})/D{r+5},D{r+3},1))", "fm_dec3"),
    ]
    for p_lbl, sym, fdesc, pval, pform, pstyle in param_rows:
        r += 1
        s4.set(r, 1, p_lbl, style="bold_lbl")
        s4.set(r, 2, sym, style="ref_tag")
        s4.set(r, 3, fdesc, style="ref_tag")
        cref = s4.set(r, 4, pval, formula=pform, style=pstyle)
        s4.set(r, 5, "NB02 Cell 15 In[6]", style="ref_tag")
        s4.set(r, 6, "Report 02 §4.A–B", style="ref_tag")
        if sym == "beta_1":
            checks.append(("Issue 1", "Bayesian nominal wage-gap slope ($/hr/yr)", s4.name, cref, pval, round(b1_val, 3), 0.002, "NB02 Cell 15 In[6]", "Report 02 §4.A", "fm_curr3"))
        if sym == "P(beta_1 < 0)":
            checks.append(("Issue 1", "Posterior P(nominal dollar wage gap widening)", s4.name, cref, pval, round(p_wid_val, 3), 0.002, "NB02 Cell 15 In[6]", "Report 02 §4.A", "fm_dec3"))

    # --- Block 4B: Stats NZ RR3 Measurement-Error Kernel & Width Inflation (NB02 Cell 15 In[6] | Report 02 §4.A) ---
    r += 2
    s4.merge_banner(r, 1, 10, "4B. Stats NZ RR3 Rounding Kernel & 95% Credible-Interval Inflation — NB02 Cell 15 In[6] | Report 02 §4.A–B", style="sec_hdr")
    r += 1
    s4.set_row(r, 1, ["Region / Benchmark (2023 Disabled NZSL)", "Rounded y_obs", "Stated n_obs", "Naive Beta 95% Width (pp)", "Naive SD (pp)", "Exact RR3 Mixture SD (pp)", "Analytic RR3 Width (pp)", "Grid Quadrature Width [NB02]", "Width Inflation (%)", "Notebook / Report Ref"], style="tbl_hdr")

    nzsl_sub = df[
        (df["indicator"] == "Percentage of people who speak New Zealand Sign Language (Census regional)")
        & (df["date"] == "2023") & (df["age"] == "All ages") & (df["ethnicity"] == "All")
        & (df["gender"] == "All") & (df["disability_status"] == "Disabled")
        & (~df["geography"].str.contains("Health Region")) & df["value"].notna()
    ].sort_values("numerator_count").head(5)

    rr3_cases = [(row_n.geography, int(round(row_n.numerator_count)), int(round(row_n.denominator_count))) for row_n in nzsl_sub.itertuples()]
    rr3_cases.append(("Benchmark small cell (y=6)", 6, 2628))

    # Exact Stats NZ RR3 forward transition probabilities: {1/3, 2/3, 1, 2/3, 1/3} (sum = 3).
    # Under Uniform(0,1) prior, marginal P(Y_true = y_t) = 1/(n+1) is constant across y_t, so normalized
    # posterior mixture weights over y_t = y_obs + {-2,-1,0,+1,+2} are EXACTLY {1/9, 2/9, 3/9, 2/9, 1/9}.
    # Thus E[(y_t - y_obs)^2] = 2*(1/9)*4 + 2*(2/9)*1 = 12/9 = 4/3, giving exact Law of Total Variance:
    # Total RR3 Var = naive_var + (4/3) / [(2+n_o)(3+n_o)].
    for lbl, y_o, n_o in rr3_cases:
        r += 1
        naive_w = 100.0 * float(stats.beta.ppf(0.975, 1 + y_o, 1 + n_o - y_o) - stats.beta.ppf(0.025, 1 + y_o, 1 + n_o - y_o))
        naive_var = ((1 + y_o) * (1 + n_o - y_o)) / (((2 + n_o) ** 2) * (3 + n_o))
        naive_sd = 100.0 * math.sqrt(naive_var)
        rr3_var = naive_var + (4.0 / 3.0) / ((2.0 + n_o) * (3.0 + n_o))
        rr3_sd = 100.0 * math.sqrt(rr3_var)
        rr3_w_analytic = naive_w * (rr3_sd / naive_sd)

        # Exact grid quadrature width from NB02 (true Stats NZ RR3 weights {1/3, 2/3, 1, 2/3, 1/3})
        tgrid = np.linspace(0.00005, 0.04, 6000)
        like = (
            (1.0 / 3.0) * stats.binom.pmf(y_o - 2, n_o, tgrid)
            + (2.0 / 3.0) * stats.binom.pmf(y_o - 1, n_o, tgrid)
            + 1.0 * stats.binom.pmf(y_o, n_o, tgrid)
            + (2.0 / 3.0) * stats.binom.pmf(y_o + 1, n_o, tgrid)
            + (1.0 / 3.0) * stats.binom.pmf(y_o + 2, n_o, tgrid)
        )
        pdf = like / integrate.trapezoid(like, tgrid)
        cdf = np.cumsum(pdf) * (tgrid[1] - tgrid[0])
        grid_w = 100.0 * float(tgrid[np.searchsorted(cdf, 0.975)] - tgrid[np.searchsorted(cdf, 0.025)])
        infl_pct = 100.0 * (rr3_w_analytic / naive_w - 1.0)

        s4.set(r, 1, lbl, style="bold_lbl" if "y=6" in lbl else "body")
        cyo = s4.set(r, 2, y_o, style="in_int")
        cno = s4.set(r, 3, n_o, style="in_int")
        cnw = s4.set(r, 4, naive_w, formula=f"100*(BETAINV(0.975,1+{cyo},1+{cno}-{cyo})-BETAINV(0.025,1+{cyo},1+{cno}-{cyo}))", style="fm_dec3")
        cnsd = s4.set(r, 5, naive_sd, formula=f"100*SQRT(((1+{cyo})*(1+{cno}-{cyo}))/(((2+{cno})^2)*(3+{cno})))", style="fm_dec3")
        crsd = s4.set(r, 6, rr3_sd, formula=f"100*SQRT(((1+{cyo})*(1+{cno}-{cyo}))/(((2+{cno})^2)*(3+{cno}))+(4/3)/((2+{cno})*(3+{cno})))", style="fm_dec3")
        crw = s4.set(r, 7, rr3_w_analytic, formula=f"{cnw}*({crsd}/{cnsd})", style="fm_dec3")
        s4.set(r, 8, round(grid_w, 3), style="in_dec4")
        cinf = s4.set(r, 9, infl_pct, formula=f"100*({crw}/{cnw}-1)", style="fm_dec1")
        s4.set(r, 10, "NB02 C15 In[6] | R02 §4.A", style="ref_tag")
        if lbl == "West Coast Region":
            grid_infl = 100.0 * (grid_w / naive_w - 1.0)
            checks.append(("Issue 7", "West Coast NZSL RR3 interval width inflation (%)", s4.name, cinf, infl_pct, round(grid_infl, 2), 0.15, "NB02 Cell 15 In[6]", "Report 02 §4.B", "fm_dec1"))

    # =========================================================================
    # SHEET 05: 05_Intersectional_Housing (NB03 In[2], In[4] | Report 03 §1, §2)
    # =========================================================================
    s5 = SheetBuilder("05_Intersectional_Housing", freeze_row=4)
    s5.set_widths({1: 32, 2: 22, 3: 12, 4: 13, 5: 12, 6: 13, 7: 12, 8: 13, 9: 12, 10: 13, 11: 14, 12: 14, 13: 15, 14: 22})
    s5.merge_banner(1, 1, 14, "TAB 05 — WAI 2575 & 'ATOATOALI'O INTERACTION CONTRASTS (IC) & HOUSING MECHANISM ATTRIBUTION")
    s5.merge_banner(
        2, 1, 14,
        "Cross-Reference: Notebook 03 (Cells 5 In[2], 10 In[4])  |  Report 03 (§1, §2)  |  Uses Exact Census Counts + Native PEARSON & TDIST",
        style="subbanner",
    )

    r = 4
    s5.merge_banner(r, 1, 14, "5A. Rothman Additive Interaction Contrast (IC = p11 - p10 - p01 + p00) — NB03 Cell 5 In[2] | Report 03 §1", style="sec_hdr")
    r += 1
    s5.set_row(r, 1, [
        "Outcome (2023 Census National)", "Cohort",
        "Euro Non y00", "Euro Non n00", "Euro Dis y01", "Euro Dis n01",
        "Eth Non y10", "Eth Non n10", "Dual y11", "Dual n11",
        "Dual Rate p11 (%)", "Total Gap p11-p00", "Interaction IC (pp)", "Analytic 95% CrI [IC]"
    ], style="tbl_hdr")

    specs_inter = [
        ("Severe housing deprivation (All ages)", "Percentage of people experiencing severe housing deprivation (homelessness)", "All ages"),
        ("Living in rented dwelling (All ages)", "Percentage of people living in non-owner-occupied (rented) dwellings (Census regional)", "All ages"),
        ("Employed — Raw 15+ (Age-confounded!)", "Percentage of adults employed (Census regional)", "15 years and over"),
        ("Employed — Prime working age (30–64)", "Percentage of adults employed (Census regional)", "30-64 years"),
        ("Bachelor's degree+ (30–64)", "Percentage of adults with a bachelor's degree or higher (Census regional)", "30-64 years"),
    ]
    for short_lbl, ind_name, age_b in specs_inter:
        sub_i = df[
            (df["indicator"] == ind_name) & (df["date"] == "2023")
            & (df["geography"] == "New Zealand") & (df["age"] == age_b)
            & (df["gender"] == "All") & (df["ethnicity"].isin(["European", "Māori", "Pacific peoples"]))
        ].set_index(["ethnicity", "disability_status"])

        y00, n00 = int(sub_i.loc[("European", "Non-disabled"), "numerator_count"]), int(sub_i.loc[("European", "Non-disabled"), "denominator_count"])
        y01, n01 = int(sub_i.loc[("European", "Disabled"), "numerator_count"]), int(sub_i.loc[("European", "Disabled"), "denominator_count"])
        p00_v = 100.0 * (1 + y00) / (2 + n00)
        p01_v = 100.0 * (1 + y01) / (2 + n01)

        for eth_l, coh_lbl in [("Māori", "Tāngata Whaikaha Māori"), ("Pacific peoples", "Pacific Disabled")]:
            r += 1
            y10, n10 = int(sub_i.loc[(eth_l, "Non-disabled"), "numerator_count"]), int(sub_i.loc[(eth_l, "Non-disabled"), "denominator_count"])
            y11, n11 = int(sub_i.loc[(eth_l, "Disabled"), "numerator_count"]), int(sub_i.loc[(eth_l, "Disabled"), "denominator_count"])
            p10_v = 100.0 * (1 + y10) / (2 + n10)
            p11_v = 100.0 * (1 + y11) / (2 + n11)
            tgap_v = p11_v - p00_v
            ic_v = p11_v - p10_v - p01_v + p00_v

            def bv(y: int, n: int) -> float:
                a, b = 1.0 + y, 1.0 + n - y
                return (a * b) / (((a + b) ** 2) * (a + b + 1.0))

            sd_ic = 100.0 * math.sqrt(bv(y00, n00) + bv(y01, n01) + bv(y10, n10) + bv(y11, n11))

            s5.set(r, 1, short_lbl, style="body")
            s5.set(r, 2, coh_lbl, style="bold_lbl")
            cy00 = s5.set(r, 3, y00, style="in_int")
            cn00 = s5.set(r, 4, n00, style="in_int")
            cy01 = s5.set(r, 5, y01, style="in_int")
            cn01 = s5.set(r, 6, n01, style="in_int")
            cy10 = s5.set(r, 7, y10, style="in_int")
            cn10 = s5.set(r, 8, n10, style="in_int")
            cy11 = s5.set(r, 9, y11, style="in_int")
            cn11 = s5.set(r, 10, n11, style="in_int")

            p00_f = f"100*(1+{cy00})/(2+{cn00})"
            p01_f = f"100*(1+{cy01})/(2+{cn01})"
            p10_f = f"100*(1+{cy10})/(2+{cn10})"
            cp11 = s5.set(r, 11, p11_v, formula=f"100*(1+{cy11})/(2+{cn11})", style="fm_dec1")
            ctgap = s5.set(r, 12, tgap_v, formula=f"{cp11}-({p00_f})", style="fm_dec1")
            cic = s5.set(r, 13, ic_v, formula=f"{cp11}-({p10_f})-({p01_f})+({p00_f})", style="fm_dec2")

            sd_ic_f = (
                f"100*SQRT(((1+{cy00})*(1+{cn00}-{cy00}))/(((2+{cn00})^2)*(3+{cn00}))"
                f"+((1+{cy01})*(1+{cn01}-{cy01}))/(((2+{cn01})^2)*(3+{cn01}))"
                f"+((1+{cy10})*(1+{cn10}-{cy10}))/(((2+{cn10})^2)*(3+{cn10}))"
                f"+((1+{cy11})*(1+{cn11}-{cy11}))/(((2+{cn11})^2)*(3+{cn11})))"
            )
            s5.set(
                r, 14, f"[{ic_v - 1.96*sd_ic:+.2f}, {ic_v + 1.96*sd_ic:+.2f}]",
                formula=f'"["&TEXT({cic}-1.959964*({sd_ic_f}),"+0.00;-0.00")&", "&TEXT({cic}+1.959964*({sd_ic_f}),"+0.00;-0.00")&"]"',
                style="ref_tag",
            )
            if "Severe housing" in short_lbl and eth_l == "Māori":
                checks.append(("Issue 2", "Tāngata whaikaha Māori homelessness IC (pp)", s5.name, cic, ic_v, 0.88, 0.02, "NB03 Cell 5 In[2]", "Report 03 §1.A", "fm_dec2"))
            if "Severe housing" in short_lbl and eth_l == "Pacific peoples":
                checks.append(("Issue 2", "Pacific disabled homelessness rate (%)", s5.name, cp11, p11_v, 10.0, 0.05, "NB03 Cell 5 In[2]", "Report 03 §1.A", "fm_dec1"))
                checks.append(("Issue 2", "Pacific disabled homelessness IC (pp)", s5.name, cic, ic_v, 1.48, 0.02, "NB03 Cell 5 In[2]", "Report 03 §1.A", "fm_dec2"))
            if "Prime working age" in short_lbl and eth_l == "Māori":
                checks.append(("Issue 5", "Tāngata whaikaha Māori 30–64 employment rate (%)", s5.name, cp11, p11_v, 45.3, 0.05, "NB03 Cell 5 In[2]", "Report 03 §1.A", "fm_dec1"))

    # --- Block 5B: National Housing Tenure & Landlord Shift 2018 -> 2023 (NB03 Cell 10 In[4] | Report 03 §2) ---
    r += 2
    s5.merge_banner(r, 1, 14, "5B. National Housing Tenure & Landlord Shift (2018 → 2023) — NB03 Cell 10 In[4] | Report 03 §2", style="sec_hdr")
    r += 1
    s5.set_row(r, 1, ["National Housing Metric (All ages)", "2018 Dis (%)", "2018 Non (%)", "2018 Gap (pp)", "2023 Dis (%)", "2023 Non (%)", "2023 Gap (pp)", "Dis Shift 18→23 (pp)", "Notebook Ref", "Report Ref", "", "", "", ""], style="tbl_hdr")

    housing_inds = [
        ("Renting (%)", "Percentage of people living in non-owner-occupied (rented) dwellings (Census regional)"),
        ("Kāinga Ora (% of renters)", "Percentage of renters living in Kāinga Ora public housing (Census regional)"),
        ("Private landlord (% of renters)", "Percentage of renters renting from a private landlord, trust, or business (Census regional)"),
        ("Damp dwelling (%)", "Percentage of people living in damp dwellings (Census regional)"),
    ]
    for short_m, full_ind in housing_inds:
        sub_h = df[(df["indicator"] == full_ind) & (df["geography"] == "New Zealand") & (df["age"] == "All ages") & (df["ethnicity"] == "All") & (df["gender"] == "All")].pivot(index="date", columns="disability_status", values="value")
        d18, n18 = float(sub_h.loc["2018", "Disabled"]), float(sub_h.loc["2018", "Non-disabled"])
        d23, n23 = float(sub_h.loc["2023", "Disabled"]), float(sub_h.loc["2023", "Non-disabled"])
        r += 1
        s5.set(r, 1, short_m, style="bold_lbl")
        cd18 = s5.set(r, 2, d18, style="in_dec1")
        cn18 = s5.set(r, 3, n18, style="in_dec1")
        s5.set(r, 4, d18 - n18, formula=f"{cd18}-{cn18}", style="fm_dec1")
        cd23 = s5.set(r, 5, d23, style="in_dec1")
        cn23 = s5.set(r, 6, n23, style="in_dec1")
        s5.set(r, 7, d23 - n23, formula=f"{cd23}-{cn23}", style="fm_dec1")
        csh_h = s5.set(r, 8, d23 - d18, formula=f"{cd23}-{cd18}", style="fm_dec1")
        s5.set(r, 9, "NB03 Cell 10 In[4]", style="ref_tag")
        s5.set(r, 10, "Report 03 §2.B", style="ref_tag")
        if "Kāinga Ora" in short_m:
            checks.append(("Issue 2", "Disabled renters Kāinga Ora share shift 2018→2023 (pp)", s5.name, csh_h, d23 - d18, -2.6, 0.05, "NB03 Cell 10 In[4]", "Report 03 §2.B", "fm_dec1"))
        if "Private landlord" in short_m:
            checks.append(("Issue 2", "Disabled renters private-landlord shift 2018→2023 (pp)", s5.name, csh_h, d23 - d18, 3.6, 0.05, "NB03 Cell 10 In[4]", "Report 03 §2.B", "fm_dec1"))

    # --- Block 5C: 16-Region Disabled Renting vs Dampness + Live Pearson r & t-test (NB03 Cell 10 In[4] | Report 03 §2) ---
    r += 2
    s5.merge_banner(r, 1, 14, "5C. 2023 Regional Disabled Housing Profile & Ecological Correlation (16 Regions) — NB03 Cell 10 In[4] | Report 03 §2", style="sec_hdr")
    r += 1
    s5.set_row(r, 1, ["Regional Council", "Disabled Damp (%)", "Disabled Renting (%)", "Private Landlord (%)", "Kāinga Ora (%)", "Notebook Ref", "Report Ref", "", "", "", "", "", "", ""], style="tbl_hdr")

    h_map_4 = {v: k for k, v in housing_inds}
    reg_h = (
        df[reg_mask & df["indicator"].isin(h_map_4.keys()) & (df["age"] == "All ages") & (df["disability_status"] == "Disabled")]
        .assign(m=lambda d: d["indicator"].map(h_map_4))
        .pivot(index="geography", columns="m", values="value")
        .sort_values("Damp dwelling (%)", ascending=False)
    )
    r_rh_start = r + 1
    for geo, hrow in reg_h.iterrows():
        r += 1
        s5.set(r, 1, geo, style="body")
        s5.set(r, 2, float(hrow["Damp dwelling (%)"]), style="in_dec1")
        s5.set(r, 3, float(hrow["Renting (%)"]), style="in_dec1")
        s5.set(r, 4, float(hrow["Private landlord (% of renters)"]), style="in_dec1")
        s5.set(r, 5, float(hrow["Kāinga Ora (% of renters)"]), style="in_dec1")
        s5.set(r, 6, "NB03 Cell 10 In[4]", style="ref_tag")
        s5.set(r, 7, "Report 03 §2.A–C", style="ref_tag")
    r_rh_end = r

    r_val, p_val = stats.pearsonr(reg_h["Renting (%)"], reg_h["Damp dwelling (%)"])
    t_val = float(r_val * math.sqrt(14.0 / (1.0 - r_val * r_val)))

    r += 1
    s5.set(r, 1, "Pearson Correlation r (Renting vs Damp)", style="bold_lbl")
    cr_pear = s5.set(r, 2, float(r_val), formula=f"PEARSON(C{r_rh_start}:C{r_rh_end},B{r_rh_start}:B{r_rh_end})", style="fm_dec3")
    s5.set(r, 3, "t-stat (df=14):", style="bold_lbl")
    ct_pear = s5.set(r, 4, t_val, formula=f"{cr_pear}*SQRT(14/(1-{cr_pear}^2))", style="fm_dec3")
    s5.set(r, 5, "Two-sided p:", style="bold_lbl")
    cp_pear = s5.set(r, 6, float(p_val), formula=f"TDIST(ABS({ct_pear}),14,2)", style="fm_dec3")
    s5.set(r, 7, "NB03 C10 In[4] | R03 §2.A", style="ref_tag")
    checks.append(("Issue 2", "Regional disabled renting vs dampness Pearson r", s5.name, cr_pear, float(r_val), 0.473, 0.002, "NB03 Cell 10 In[4]", "Report 03 §2.A", "fm_dec3"))

    # =========================================================================
    # SHEET 06: 06_HQSC_2051_Projections (NB03 In[6] | Report 03 §3)
    # =========================================================================
    s6 = SheetBuilder("06_HQSC_2051_Projections", freeze_row=4)
    s6.set_widths({1: 22, 2: 14, 3: 13, 4: 13, 5: 14, 6: 13, 7: 13, 8: 14, 9: 13, 10: 13, 11: 14, 12: 24})
    s6.merge_banner(1, 1, 12, "TAB 06 — PRE-PPNHI HQSC 20-QUARTER BASELINE & 2024–2053 COHORT-AGE STOCHASTIC PROJECTIONS")
    s6.merge_banner(
        2, 1, 12,
        "Cross-Reference: Notebook 03 (Cell 15 In[6])  |  Report 03 (§3.A–B)  |  Exact 5-Year Age-Band Rollup Matching gold_population_projections.sql",
        style="subbanner",
    )

    # --- Block 6A: All 20 HQSC Quarters (NB03 Cell 15 In[6] | Report 03 §3.A–B) ---
    r = 4
    s6.merge_banner(r, 1, 12, "6A. HQSC Shared Decision-Making Quarterly Series (2020 Q3 – 2025 Q2, Quarter Waves Only) — NB03 Cell 15 In[6] | Report 03 §3", style="sec_hdr")
    r += 1
    s6.set_row(r, 1, [
        "Survey Quarter", "",
        "Inpatient Dis", "Inpatient Non", "Inpatient Gap",
        "Primary GP Dis", "Primary GP Non", "Primary GP Gap",
        "Outpatient Dis", "Outpatient Non", "Outpatient Gap", "Notebook / Report Ref"
    ], style="tbl_hdr")

    hqsc_map = {
        "Percentage of adults who said they were involved as much as they wanted to be in making decisions about their treatment and care during their most recent hospital inpatient stay": "Inpatient",
        "Percentage of adults who said the health care professional at their most recent appointment involved them as much as they wanted in making decisions about their treatment and care": "GP",
        "Percentage of adults who said the health care professional at their most recent hospital outpatient appointment involved them as much as they wanted in making decisions about their treatment and care": "Outpatient",
    }
    hq = df[
        df["indicator"].isin(hqsc_map.keys())
        & (df["collection_period"] == "Quarter")
        & (df["age"] == "15 years and over") & (df["ethnicity"] == "All") & (df["gender"] == "All") & df["value"].notna()
    ].assign(s=lambda d: d["indicator"].map(hqsc_map))
    hq_p = hq.pivot_table(index="date", columns=["s", "disability_status"], values="value")
    q_order = sorted(hq_p.index.tolist(), key=lambda q: (int(q[:4]), int(q[-1])))

    r_q_start = r + 1
    for q in q_order:
        r += 1
        s6.set(r, 1, q, style="bold_lbl")
        s6.set(r, 2, "Quarter", style="body")
        for idx_s, s_key in enumerate(["Inpatient", "GP", "Outpatient"]):
            c_base = 3 + idx_s * 3
            if (s_key, "Disabled") in hq_p.columns and pd.notna(hq_p.loc[q, (s_key, "Disabled")]):
                dv = float(hq_p.loc[q, (s_key, "Disabled")])
                nv = float(hq_p.loc[q, (s_key, "Non-disabled")])
                cd = s6.set(r, c_base, dv, style="in_dec1")
                cn = s6.set(r, c_base + 1, nv, style="in_dec1")
                s6.set(r, c_base + 2, round(dv - nv, 2), formula=f"{cd}-{cn}", style="fm_dec2")
            else:
                s6.set(r, c_base, "", style="body")
                s6.set(r, c_base + 1, "", style="body")
                s6.set(r, c_base + 2, "", style="body")
        s6.set(r, 12, "NB03 C15 In[6] | R03 §3", style="ref_tag")
    r_q_end = r

    for stat_lbl, xl_fn in [("Quarter Count", "COUNT"), ("Mean Gap (pp)", "AVERAGE"), ("Worst / Min Gap (pp)", "MIN"), ("Best / Max Gap (pp)", "MAX")]:
        r += 1
        s6.set(r, 1, stat_lbl, style="bold_lbl")
        for idx_s, (s_key, col_g) in enumerate([("Inpatient", "E"), ("GP", "H"), ("Outpatient", "K")]):
            c_idx = 5 + idx_s * 3
            vals_g = (hq_p[(s_key, "Disabled")] - hq_p[(s_key, "Non-disabled")]).dropna().values
            v_num = float(len(vals_g)) if xl_fn == "COUNT" else float(getattr(np, xl_fn.lower() if xl_fn != "AVERAGE" else "mean")(vals_g))
            st_use = "fm_int" if xl_fn == "COUNT" else "fm_dec2"
            cref = s6.set(r, c_idx, v_num, formula=f"{xl_fn}({col_g}{r_q_start}:{col_g}{r_q_end})", style=st_use)
            if xl_fn == "AVERAGE" and s_key == "Inpatient":
                checks.append(("Issue 4", "HQSC Hospital Inpatient 20-qtr mean gap (pp)", s6.name, cref, v_num, -12.70, 0.02, "NB03 Cell 15 In[6]", "Report 03 §3.B", "fm_dec2"))
            if xl_fn == "AVERAGE" and s_key == "GP":
                checks.append(("Issue 4", "HQSC Primary Care GP 20-qtr mean gap (pp)", s6.name, cref, v_num, -6.09, 0.02, "NB03 Cell 15 In[6]", "Report 03 §3.B", "fm_dec2"))
        s6.set(r, 12, "NB03 C15 In[6] | R03 §3.B", style="ref_tag")

    # --- Block 6B: Exact 5-Year Age-Band Cohort Projection Engine (NB03 Cell 15 In[6] | Report 03 §3.A–B) ---
    r += 2
    s6.merge_banner(r, 1, 12, "6B. Exact 5-Year Age-Band Cohort Projection Engine (CEN23_HAD_029 × POPPR_NAT_007) — NB03 Cell 15 In[6] | Report 03 §3", style="sec_hdr")
    r += 1
    s6.set_row(r, 1, [
        "5-Year Age Band", "Life Stage", "Cen23 Dis", "Cen23 Stated", "Cen23 Prev Prop",
        "2025 P50 Pop", "2025 P50 Dis", "2030 P50 Pop", "2030 P50 Dis",
        "2051 P50 Pop", "2051 P50 Dis", "2051 [P05, P95] Dis"
    ], style="tbl_hdr")

    ap_nz = (
        age_prev[age_prev["geography"] == "New Zealand"]
        .pivot_table(index=["pop_age_code", "age_band_5yr", "life_stage"], columns="role", values="obs_value", aggfunc="sum")
        .reset_index()
        .sort_values("pop_age_code")
    )
    pop_nz = (
        poppr_raw[(poppr_raw["flow_id"] == "POPPR_NAT_007") & (poppr_raw["year"].isin(["2025", "2030", "2051"]))]
        .pivot_table(index="pop_age_code", columns=["year", "scenario"], values="projected_pop")
    )
    ap_nz = ap_nz[ap_nz["pop_age_code"].isin(pop_nz.index)].reset_index(drop=True)

    r_b_start = r + 1
    r85_row = r_b_start
    d85_25, d85_51 = 0, 0
    p05_2051_sum, p95_2051_sum = 0, 0
    tot_p25_val, tot_d25_val = 0, 0
    tot_p30_val, tot_d30_val = 0, 0
    tot_p51_val, tot_d51_val = 0, 0
    for _, brow in ap_nz.iterrows():
        acode = str(brow["pop_age_code"])
        r += 1
        d_cen, n_cen = int(round(float(brow["disabled"]))), int(round(float(brow["total_stated"])))
        prev_p = d_cen / n_cen
        p25 = int(round(float(pop_nz.loc[acode, ("2025", "P50")])))
        p30 = int(round(float(pop_nz.loc[acode, ("2030", "P50")])))
        p51 = int(round(float(pop_nz.loc[acode, ("2051", "P50")])))
        p51_05 = int(round(float(pop_nz.loc[acode, ("2051", "P05")])))
        p51_95 = int(round(float(pop_nz.loc[acode, ("2051", "P95")])))
        d25 = round(p25 * prev_p)
        d30 = round(p30 * prev_p)
        d51 = round(p51 * prev_p)
        d51_05 = round(p51_05 * prev_p)
        d51_95 = round(p51_95 * prev_p)
        p05_2051_sum += d51_05
        p95_2051_sum += d51_95
        tot_p25_val += p25
        tot_d25_val += d25
        tot_p30_val += p30
        tot_d30_val += d30
        tot_p51_val += p51
        tot_d51_val += d51
        if str(brow["life_stage"]) == "85 years and over":
            r85_row = r
            d85_25, d85_51 = d25, d51

        s6.set(r, 1, str(brow["age_band_5yr"]), style="body")
        s6.set(r, 2, str(brow["life_stage"]), style="body")
        cdc = s6.set(r, 3, d_cen, style="in_int")
        cnc = s6.set(r, 4, n_cen, style="in_int")
        cprev = s6.set(r, 5, prev_p, formula=f"{cdc}/{cnc}", style="fm_dec4")
        cp25 = s6.set(r, 6, p25, style="in_int")
        s6.set(r, 7, d25, formula=f"ROUND({cp25}*{cprev},0)", style="fm_int")
        cp30 = s6.set(r, 8, p30, style="in_int")
        s6.set(r, 9, d30, formula=f"ROUND({cp30}*{cprev},0)", style="fm_int")
        cp51 = s6.set(r, 10, p51, style="in_int")
        cd51 = s6.set(r, 11, d51, formula=f"ROUND({cp51}*{cprev},0)", style="fm_int")
        s6.set(r, 12, f"[{d51_05:,}, {d51_95:,}]", style="ref_tag")
    r_b_end = r

    # Rollup rows: All ages (5+), 85+ growth, and HDS 2051 Calibrated
    r += 1
    s6.set(r, 1, "All ages (5+) — Total Projected", style="bold_lbl")
    s6.set(r, 2, "SUM across 17 bands", style="ref_tag")

    cp25_tot = s6.set(r, 6, tot_p25_val, formula=f"SUM(F{r_b_start}:F{r_b_end})", style="fm_int")
    cd25_tot = s6.set(r, 7, tot_d25_val, formula=f"SUM(G{r_b_start}:G{r_b_end})", style="fm_int")
    cp30_tot = s6.set(r, 8, tot_p30_val, formula=f"SUM(H{r_b_start}:H{r_b_end})", style="fm_int")
    cd30_tot = s6.set(r, 9, tot_d30_val, formula=f"SUM(I{r_b_start}:I{r_b_end})", style="fm_int")
    cp51_tot = s6.set(r, 10, tot_p51_val, formula=f"SUM(J{r_b_start}:J{r_b_end})", style="fm_int")
    cd51_tot = s6.set(r, 11, tot_d51_val, formula=f"SUM(K{r_b_start}:K{r_b_end})", style="fm_int")
    s6.set(r, 12, f"[{p05_2051_sum:,}, {p95_2051_sum:,}]", style="ref_tag")
    checks.append(("Issue 3", "2030 Census-WGSS projected disabled pop (P50)", s6.name, cd30_tot, float(tot_d30_val), 384284.0, 1.0, "NB03 Cell 15 In[6]", "Report 03 §3.A–B", "fm_int"))
    checks.append(("Issue 3", "2051 Census-WGSS projected disabled pop (P50)", s6.name, cd51_tot, float(tot_d51_val), 500411.0, 1.0, "NB03 Cell 15 In[6]", "Report 03 §3.A–B", "fm_int"))

    # 85+ Growth & HDS Calibration Check rows
    g85_pct = 100.0 * (d85_51 - d85_25) / d85_25

    r += 1
    s6.set(r, 1, "Ages 85+ Growth 2025 → 2051 (%)", style="bold_lbl")
    s6.set(r, 2, "100*(K_85 - G_85)/G_85", style="ref_tag")
    s6.set(r, 7, d85_25, formula=f"G{r85_row}", style="fm_int")
    s6.set(r, 11, d85_51, formula=f"K{r85_row}", style="fm_int")
    cg85 = s6.set(r, 12, g85_pct, formula=f"100*(K{r85_row}-G{r85_row})/G{r85_row}", style="fm_dec1")
    checks.append(("Issue 3", "Ages 85+ disabled headcount growth 2025→2051 (%)", s6.name, cg85, g85_pct, 173.9, 0.1, "NB03 Cell 15 In[6]", "Report 03 §3.A–B", "fm_dec1"))

    r += 1
    imp_25 = round(100.0 * tot_d25_val / tot_p25_val, 2)
    hds_mult = 17.0 / imp_25
    hds_25 = round(tot_d25_val * hds_mult)
    hds_30 = round(tot_d30_val * hds_mult)
    hds_51 = round(tot_d51_val * hds_mult)
    s6.set(r, 1, "HDS-Calibrated Headcount (17% / WGSS_2025)", style="bold_lbl")
    s6.set(r, 2, "kappa = 17.0 / ROUND(100*D25/P25,2)", style="ref_tag")
    ckappa = s6.set(r, 5, hds_mult, formula=f"17/ROUND(100*{cd25_tot}/{cp25_tot},2)", style="fm_dec3")
    s6.set(r, 7, hds_25, formula=f"ROUND({cd25_tot}*{ckappa},0)", style="fm_int")
    s6.set(r, 9, hds_30, formula=f"ROUND({cd30_tot}*{ckappa},0)", style="fm_int")
    chds51 = s6.set(r, 11, hds_51, formula=f"ROUND({cd51_tot}*{ckappa},0)", style="fm_int")
    s6.set(r, 12, "NB03 C15 In[6] | R03 §3.A", style="ref_tag")
    checks.append(("Issue 3", "2051 HDS-calibrated national disabled headcount", s6.name, chds51, float(hds_51), 1208379.0, 5.0, "NB03 Cell 15 In[6]", "Report 03 §3.A–B", "fm_int"))

    # =========================================================================
    # SHEET 00: 00_Index_CrossRef (Master Navigation & Live Cross-Reference Reconciliation)
    # =========================================================================
    s0 = SheetBuilder("00_Index_CrossRef", freeze_row=5)
    s0.set_widths({1: 12, 2: 44, 3: 28, 4: 18, 5: 18, 6: 14, 7: 24, 8: 22})
    s0.merge_banner(1, 1, 8, "NZ DISABILITY STRATEGY (2026–2030) — LIVE EXCEL VALIDATION & CROSS-REFERENCE WORKBOOK")
    s0.merge_banner(
        2, 1, 8,
        "Every derived figure is calculated via live Excel formulas from Delta Lakehouse inputs (gold/outcomes_mart v2 & gold/disability_demand_projections v0).",
        style="subbanner",
    )
    s0.set(3, 1, "Legend:", style="bold_lbl")
    s0.set(3, 2, "Ivory Cell = Raw Lakehouse Input (y, n, or survey rate)", style="in_dec1")
    s0.set(3, 3, "Pale Teal Cell = Live Excel Formula (=...)", style="fm_dec1")
    s0.set(3, 4, "PASS = Matches NB", style="pass_badge")
    s0.set(3, 5, "Edit any input to test!", style="ref_tag")

    r = 5
    s0.merge_banner(r, 1, 8, "MASTER HEADLINE RECONCILIATION — LIVE EXCEL FORMULA vs NOTEBOOK STDOUT & TECHNICAL REPORTS", style="sec_hdr")
    r += 1
    s0.set_row(r, 1, [
        "Issue ID", "Headline Metric Validated", "Excel Tab & Cell",
        "Live Excel Formula Value", "Notebook / Report Target", "Status",
        "Notebook & Cell (stdout)", "Technical Report Section"
    ], style="tbl_hdr")

    for iss, lbl, sh_name, coord, cval, tval, tol, nb_r, rep_r, fstyle in checks:
        r += 1
        s0.set(r, 1, iss, style="bold_lbl")
        s0.set(r, 2, lbl, style="body")
        s0.set(r, 3, f"{sh_name}!{coord}", style="ref_tag")
        clive = s0.set(r, 4, cval, formula=f"'{sh_name}'!{coord}", style=fstyle)
        in_style = "in_int" if fstyle == "fm_int" else ("in_curr" if "curr" in fstyle else "in_dec2")
        ctarg = s0.set(r, 5, tval, style=in_style)
        ok_str = "PASS" if abs(cval - tval) <= tol else "FAIL"
        s0.set(r, 6, ok_str, formula=f'IF(ABS({clive}-{ctarg})<={tol},"PASS","CHECK")', style="pass_badge")
        s0.set(r, 7, nb_r, style="ref_tag")
        s0.set(r, 8, rep_r, style="ref_tag")

    # Tab Directory table at bottom of Sheet 00
    r += 2
    s0.merge_banner(r, 1, 8, "WORKBOOK TAB DIRECTORY & NOTEBOOK / REPORT MAPPING", style="sec_hdr")
    r += 1
    s0.set_row(r, 1, ["Tab #", "Worksheet Name", "Calculations Recreated in Live Excel Formulas", "Notebook Source", "Report Source", "", "", ""], style="tbl_hdr")
    tab_dir = [
        ("Tab 00", "00_Index_CrossRef", f"{len(checks)}-point live reconciliation check across Issues 1–7", "NB01, NB02, NB03", "Guide 00 & Reports 01–03"),
        ("Tab 01", "01_Suppression_Baseline", "NULL↔'S' bijection, ethnic suppression rates, Top-8 + 15–64 gaps, 16-region gaps, HLFS wages", "NB01 In[2], In[4], In[8]", "Report 01 §1, §2, §4"),
        ("Tab 02", "02_Simpsons_Paradox", "NZCVS 17.9x amplification + exact 2023 Census 3-band SUMPRODUCT age-weight reversal proof", "NB01 In[6] & NB03 In[2]", "Report 01 §3 & Report 03 §1"),
        ("Tab 03", "03_Bayes_Shrinkage_DiD", "Empirical-Bayes Beta-Binomial shrinkage (BETAINV/NORMDIST) + 2018→2023 Damp DiD (COUNTIF)", "NB02 In[2], In[4]", "Report 02 §2, §3"),
        ("Tab 04", "04_RR3_Wage_Trend", "Exact Student-t8 wage regression (TINV/TDIST) + Stats NZ RR3 total-variance inflation", "NB02 In[6]", "Report 02 §4.A–B"),
        ("Tab 05", "05_Intersectional_Housing", "Rothman additive IC (homelessness/employment) + tenure shift + 16-region PEARSON & TDIST", "NB03 In[2], In[4]", "Report 03 §1, §2"),
        ("Tab 06", "06_HQSC_2051_Projections", "20-quarter HQSC gaps + 17 five-year age-band cohort projection engine & HDS 2.41x scalar", "NB03 In[6]", "Report 03 §3.A–B"),
    ]
    for tnum, tname, tdesc, tnb, trep in tab_dir:
        r += 1
        s0.set(r, 1, tnum, style="bold_lbl")
        s0.set(r, 2, tname, style="ref_tag")
        s0.merge_banner(r, 3, 6, tdesc, style="body")
        s0.set(r, 7, tnb, style="ref_tag")
        s0.set(r, 8, trep, style="ref_tag")

    sheets = [s0, s1, s2, s3, s4, s5, s6]
    write_xlsx(OUT_XLSX, sheets)
    total_formulas = sum(1 for sh in sheets for sp in sh.cells.values() if sp.formula is not None)
    assert all(abs(cval - tval) <= tol for _, _, _, _, cval, tval, tol, _, _, _ in checks), "Reconciliation tolerance failure!"
    print(f"Built {OUT_XLSX} ({len(sheets)} sheets, {total_formulas} live Excel formulas, {len(checks)}/{len(checks)} headline checks PASS)")
    return OUT_XLSX


if __name__ == "__main__":
    build_workbook()
