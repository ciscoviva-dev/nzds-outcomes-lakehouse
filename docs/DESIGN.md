# System Architecture & Statistical Design Document

**System:** NZ Disability Strategy (2026–2030) — Automated Delta Lakehouse, Bayesian Analytics & WCAG 2.2 AA Explorer  
**Document Version:** `2.0.0` (Canonical As-Built + Phase 2 Crown Adoption Blueprint)  
**Repository:** [`github.com/ciscoviva-dev/nzds-outcomes-lakehouse`](https://github.com/ciscoviva-dev/nzds-outcomes-lakehouse)  
**Live Deployment:** [`ciscoviva-dev.github.io/nzds-outcomes-lakehouse`](https://ciscoviva-dev.github.io/nzds-outcomes-lakehouse/)  
**License:** `MIT` (Code, SQL, Notebooks) · `CC BY 4.0` (Crown Statistical Data)

> [!IMPORTANT]
> **Independent Prototype Notice:** This platform is an independent open-source engineering and statistical reference implementation built exclusively on published Crown datasets (Whaikaha baseline CSV, Stats NZ SDMX Open Data API, Ministry of Health NZHS, and HQSC patient experience surveys). It is designed so public-sector data teams can inspect, validate, fork, or lift the pipeline onto enterprise cloud infrastructure.

---

## 1. Problem Statement & System Goals

Public monitoring of the **New Zealand Disability Strategy 2026–2030** faces five structural engineering and statistical challenges:

1. **Accessibility Deficit in BI Tooling:** Embedded iframe dashboards (e.g., Power BI without HTML table fallbacks or URL-addressable state) create keyboard, screen-reader, and contrast barriers for disabled users—violating *UNCRPD Article 9 & Article 31*.
2. **Manual, Siloed Data Refreshes:** Official baseline indicators span eight government collections (`HLFS`, `GSS`, `NZCVS`, `NZHS`, `HQSC`, `Census`, `HES`, `YHWS`, `HILS`), historically assembled manually as national-only CSV snapshots without subnational or longitudinal API automation.
3. **Severe Statistical Traps in Official Aggregates:**
   - **Simpson's Age-Confounding (`17.9×` masking):** Only `5` of `45` baseline indicators publish age-standardised series; raw `15+` comparisons mask `94.4%` of criminal victimisation disparity (`+0.58 pp` raw vs. `+10.37 pp` age-standardised) and invert ethnic employment rankings (`32.7%` European vs. `38.6%` Māori at `15+`, reversing to `53.3%` vs. `45.3%` in prime working age `30–64`).
   - **Asymmetric Confidentiality Erasure:** `109 / 109` (`100%`) of suppressed cells in the official baseline occur in the `Disabled` cohort, and regional Census suppression erases `45.4%` of MELAA and `30.0%` of Pacific slices versus `15.0%` of European slices.
   - **Small-Area Volatility & RR3 Perturbation:** Subnational × ethnic disability denominators drop to $n = 33\text{–}60$ and are perturbed by Stats NZ Random Rounding to Base 3 (RR3), causing wild unpooled league-table swings and `>100%` ratios when multi-code numerators are summed naively over tiny denominators.
4. **Unverified Analytical Narratives:** Static slide decks and prose reports quickly drift from underlying data when new quarterly or annual releases arrive unless statistical execution, spreadsheet reconciliation, and PDF rendering are coupled into a single deterministic CI gate.
5. **Cloud Lock-In vs. Local Reproducibility:** Heavyweight Spark/JVM clusters are overkill for `<100 MB` national/regional indicator cubes yet local-only SQLite/DuckDB scripts lack native ACID Delta Lake storage compatibility with **Azure Data Lake Storage Gen2 (`abfss://`)**, Azure Databricks, and Microsoft Fabric OneLake.

### Constitutional Design Invariants
All components enforce five non-negotiable invariants (see [`specs/memory/constitution.md`](../specs/memory/constitution.md)):
- **C1 — WCAG 2.2 Level AA by Construction:** Automated contrast (`4.5:1` text, `3.0:1` non-text), keyboard, live-region, and heading-hierarchy audits (`a11y_audit.py`) block every build.
- **C2 — Statistical Fidelity (Zero Fabrication):** Never impute or zero-fill suppressed (`'S'`) cells; enforce exact bijection `(value IS NULL) ⇔ (suppression = 'S')`; never fabricate finite-population design confidence intervals on full-enumeration Census counts in the explorer (while clearly labelling `Beta(1+y, 1+n-y)` intervals in the Bayesian notebooks as *superpopulation model-based credible intervals*).
- **C3 — Zero-JVM Cloud Portability:** Identical Python + ANSI `.sql` code runs against local disk (`./pipeline/lakehouse`) or Azure ADLS Gen2 (`abfss://`) via `LAKEHOUSE_URI`.
- **C4 — Cross-Verified Analytical Reproducibility:** Every headline number must reconcile across Python Lakehouse SQL, executed Jupyter `stdout`, companion $\LaTeX$ derivations, and a `793`-formula `.xlsx` audit workbook before HTML/PDF rendering proceeds.
- **C5 — Zero-Backend Static Delivery:** Pre-indexed JSON bundles and static HTML/PDF exports eliminate runtime database servers, API-key exposure, and query-injection surfaces.

---

## 2. End-to-End System Architecture

```mermaid
flowchart TB
    subgraph Upstream["1. Upstream Official Data Sources"]
      WCSV["Whaikaha Baseline CSV\n50 raw / 45 dual-arm indicators"]
      SNZ["Stats NZ SDMX 2.1 REST API\nDSD XML + Positional Key CSVs\n(16 Extended + POPPR Projections)"]
      MOH["MoH NZHS Series\nLocal / Cached Extract"]
    end

    subgraph Medallion["2. Standalone Delta Lakehouse (pipeline/nzds_pipeline)"]
      B["BRONZE (Delta Parquet)\nwhaikaha_baseline · moh_nzhs_raw\nstats_nz_census_raw · stats_nz_hlfs_raw\nstats_nz_age_prev_raw · stats_nz_poppr_raw\nmeta_dimensions · meta_codelists"]
      S["SILVER (ANSI SQL via DataFusion)\nhlfs_income · census_rates\nobservations · excluded_indicators\n[RR3 n < 20 -> 'S', [0,100] clamp]"]
      G["GOLD (ACID MERGE Upserts)\noutcomes_mart (v2: 61,033 rows, 61 inds)\ndisability_demand_projections (2,235 rows)\nreconciliation_audit"]
      B --> S --> G
    end

    subgraph Analytics["3. Deterministic Analytical & Validation Engine (notebooks/build)"]
      NB["Headless Jupyter Execution (nbclient)\nNB01 EDA · NB02 Bayesian · NB03 Strategy"]
      XLS["OpenXML .xlsx Generator\n7 Tabs · 793 Live Formulas · 31 Checks"]
      VER["Verification Gate (verify_all.py)\n0 Cell Errors · 10 PNGs · Link & XML Audit"]
      PDF["Offline HTML & A4 PDF Renderer\nVector SVG Math + Headless Chromium"]
      NB --> VER
      XLS --> VER
      VER --> PDF
    end

    subgraph Delivery["4. Static Web & CI/CD Delivery (app/ & .github/workflows)"]
      JSON["Compact Tuple Bundle (2.08 MB)\nindicators.json · rows.json · manifest.json"]
      NEXT["Next.js 16 Static Export (app/out)\nExplorer · /area · /measure · /analysis · /method"]
      GHP["GitHub Pages CDN\nWCAG 2.2 AA Audited"]
      JSON --> NEXT --> GHP
      PDF --> NEXT
    end

    WCSV --> B
    SNZ --> B
    MOH --> B
    G --> NB
    G --> XLS
    G --> JSON
```

---

## 3. Architecture Decision Records (ADRs)

### ADR-001: `delta-rs` + Embedded Rust DataFusion ANSI SQL over PySpark or DuckDB
- **Context:** The pipeline needs ACID table versioning, schema enforcement, time-travel auditing, SQL window/join transformations, and seamless migration to Azure Data Lake Storage Gen2 (`abfss://`) without requiring local analysts or GitHub Actions runners to install Java/Spark.
- **Decision:** Use [`deltalake`](https://delta-io.github.io/delta-rs/) (`1.6.x`) + `pyarrow` + `deltalake.QueryBuilder` (which embeds Apache Arrow DataFusion in Rust) executing pure ANSI `.sql` files in `pipeline/nzds_pipeline/sql/`.
- **Consequences:**
  - **Pros:** Sub-second startup, zero JVM/Spark dependencies, native `_delta_log` JSON transaction history readable directly by Azure Databricks, Azure Synapse, and Microsoft Fabric OneLake, and single-variable cloud cutover (`LAKEHOUSE_URI=abfss://...`).
  - **Cons / Mitigations:** DataFusion SQL dialect differs slightly from Spark SQL on exotic functions; mitigated by keeping all `.sql` files strictly ANSI-compliant (`CASE`, `SUM`, `ROUND`, `INNER JOIN`, `UNION ALL`). On restricted Windows sandboxes where Win32 hardlink/rename syscalls (`SetFileInformationByHandle`) are blocked, Delta writes run in standard user/CI contexts while read/SQL queries work everywhere.

### ADR-002: Metadata-Driven SDMX 2.1 Positional Key Filtering
- **Context:** Unfiltered Stats NZ 2023 Census cubes (e.g., `CEN23_HAD_026/all`) exceed **`940 MB`** per table because they cross-tabulate ~2,200 Statistical Area 2 (SA2) and ~88 Territorial Authority codes.
- **Decision:** Query `/rest/dataflow/STATSNZ/<FLOW_ID>/1.0?references=all` first, parse `<DimensionList>` positions and `<Codelist>` labels into `bronze/meta_dimensions` and `bronze/meta_codelists`, and dynamically construct dot-separated positional SDMX filter keys (`/rest/data/STATSNZ,<FLOW_ID>,1.0/<dim1>.<geo_codes>...<dimN>?format=csv`) restricted to **21 canonical geographies** (`New Zealand` `9999`, `16` Regional Councils `01..18`, and `4` Te Whatu Ora Health Regions `10,20,30,40` — explicitly excluding duplicate Auckland unitary TA `076`).
- **Consequences:** Reduces each API payload from `~940 MB` to **`< 1.5 MB`**, keeps full 16-flow refreshes under `30 seconds`, and stores self-documenting codelists inside Bronze Delta tables so offline unit tests can reconstruct SDMX structures without cached XML files.

### ADR-003: Stats NZ RR3 Small-Cell Suppression & Non-Imputation Contract
- **Context:** Stats NZ applies Random Rounding to Base 3 (RR3) independently to every published Census cell. When an indicator sums multiple numerator categories (e.g., Bachelor's + Honours + Master's + Doctorate in `CEN23_HAD_026`) over a tiny `"Total stated"` denominator ($n = 3$ or $6$), independent base-3 rounding can yield impossible percentages ($6 / 3 = 200\%$) or extreme rounding noise.
- **Decision:** In [`silver_census_rates.sql`](../pipeline/nzds_pipeline/sql/silver_census_rates.sql):
  1. Require explicit `"Total stated"` denominators (`77`, `777`, `7777`), never `"Total people"` (which conflates `"Not elsewhere included"` non-response with the denominator).
  2. Suppress any slice where numerator is confidentialised (`NULL`), denominator is `NULL`, or **denominator $< 20$**, setting `value = NULL` and `suppression = 'S'`.
  3. Clamp minor boundary RR3 perturbations ($189 / 186 = 101.6\%$ for $n \ge 20$) to `100.0%`: `LEAST(100.0, ROUND(100.0 * num / den, 1))`.
- **Consequences:** Guarantees $v \in [0, 100]$ across all `40,425` populated extended Census slices (`test_census_rates_bounds_and_suppression_integrity`) and preserves an exact `1-to-1` bijection between `value IS NULL` and `suppression = 'S'` (`13,084` rows in `Delta v2`).

### ADR-004: Conjugate, Empirical-Bayes & Quadrature Posteriors over Heavyweight MCMC
- **Context:** The analytical suite requires hierarchical regional shrinkage (`NB02 §2`), longitudinal Census Difference-in-Disparities (`NB02 §3`), discrete RR3 measurement-error propagation (`NB02 §4A`), 10-year wage trend inference (`NB02 §4B`), and Rothman additive interaction contrasts (`NB03 §2`)—all executable deterministically in CI in `< 30 seconds` without C++ compiler toolchains (`PyMC` / `CmdStan`).
- **Decision:** Use exact conjugate and semi-analytic Bayesian formulations in `scipy` + `numpy`:
  - **Empirical-Bayes Beta-Binomial (`Type-II MLE`):** Maximises $\sum_r [\ln B(\alpha_0+y_r, \beta_0+n_r-y_r) - \ln B(\alpha_0, \beta_0)]$ via Nelder–Mead, yielding exact conjugate regional posteriors $\text{Beta}(\hat{\alpha}_0 + y_r, \hat{\beta}_0 + n_r - y_r)$. *(Trade-off documented inline: Conditioning on point estimates $(\hat{\alpha}_0, \hat{\beta}_0)$ slightly narrows 95% HDIs relative to full hyperprior MCMC; Phase 2 can optionally add hierarchical hyperpriors when disaggregating to 67 Territorial Authorities.)*
  - **RR3 Discrete Convolution:** Marginalises exact Binomial likelihoods over $y_{\text{true}} \in \{\max(0, y_{\text{obs}}-2), \dots, y_{\text{obs}}+2\}$ with Stats NZ's exact probability-conserving forward transition weights $\{1/3, 2/3, 1, 2/3, 1/3\}$ (variance $4/3$) on a 6,000-point grid (cross-checked analytically via the Law of Total Variance in Excel).
  - **Normal–Inverse-Gamma / Student-$t_{T-2}$ Linear Regression:** Exact analytical marginalisation of $\sigma^2$ under Jeffreys prior $p(\beta, \sigma^2) \propto 1/\sigma^2$ yields a closed-form $t_8$ slope posterior—evaluated on **both** un-deflated nominal `$/hr` and inflation-free relative `%` wage gaps to prevent nominal inflation confounding.

### ADR-005: Dependency-Free OpenXML (`.xlsx`) Formula Audit & Offline SVG Math PDFs
- **Context:** Policy reviewers validate calculations in Excel and share A4 PDFs via email, while CI must prevent narrative/spreadsheet drift without relying on external CDNs (which fail behind corporate firewalls) or desktop Excel COM automation.
- **Decision:**
  1. [`xlsx_writer.py`](../notebooks/build/xlsx_writer.py) + [`build_excel_validation.py`](../notebooks/build/build_excel_validation.py) emit standards-compliant ECMA-376 OpenXML ZIP archives directly from Python's stdlib, writing **both** universal Excel formulas (`BETAINV`, `NORMDIST`, `TINV`, `TDIST`, `PEARSON`, `SUMPRODUCT` — requiring zero `_xlfn.` extensions) **and** pre-evaluated cached `<v>` values across `793` formula cells and `31` self-checking assertions.
  2. [`render_pdfs.py`](../notebooks/build/render_pdfs.py) converts $\LaTeX$ equations offline into inline vector `<svg>` via `matplotlib.mathtext`, embeds figures as base64 data URIs, and prints A4 PDFs via headless Chromium/Edge strictly *after* `verify_all.py` passes.

### ADR-006: Pre-Indexed Tuple Bundle & Static Next.js 16 Export (`GitHub Pages`)
- **Context:** Naive verbose JSON (`61,033` objects with repeated long indicator/source/geography strings) exceeds `32 MB`, degrading mobile load times.
- **Decision:** [`exporter.py`](../pipeline/nzds_pipeline/exporter.py) dictionary-encodes strings into `dims` lookup arrays and emits each observation in `rows.json` as a compact **14-element positional tuple**:
  `[indIdx, dateIdx, ageIdx, ethIdx, genIdx, statusIdx, val, low, high, stdIdx, catIdx, periodIdx, srcIdx, geoIdx]`.
- **Consequences:** Compresses `47,949` populated observations from `~32 MB` down to **`2.08 MB`** (`~340 KB` Brotli/gzipped over GitHub Pages CDN), enabling instant client-side filtering across all `61` indicators and `21` geographies with zero backend infrastructure.

---

## 4. Medallion Data Model & Schema Contracts

### 4.1 Layer Inventory (`pipeline/lakehouse/`)

| Layer | Delta Table | Rows (`v3`) | Primary / Upsert Key | Purpose |
| :--- | :--- | ---: | :--- | :--- |
| **Bronze** | `whaikaha_baseline` | 8,930 | Full-refresh overwrite | Raw official NZDS CSV observations (7,453 dual-arm + 1,477 single-arm) |
| **Bronze** | `moh_nzhs_raw` | 6 | Full-refresh overwrite | Local MoH NZHS sample fixture (`moh_nzhs_sample.csv`) for reconciliation |
| **Bronze** | `stats_nz_hlfs_raw` | 1,080 | Full-refresh overwrite | Raw SDMX observations for `INC_INC_012` & `INC_INC_016` (`2017–2026`) |
| **Bronze** | `stats_nz_census_raw` | 128,976 | Full-refresh overwrite | Raw SDMX counts across 11 Census `CEN23_*` cubes (`21` geos) |
| **Bronze** | `stats_nz_age_prev_raw` | 612 | Full-refresh overwrite | `CEN23_HAD_029` 5-year age disability & stated counts (`5–9`..`85+`) |
| **Bronze** | `stats_nz_poppr_raw` | 7,956 | Full-refresh overwrite | `POPPR_NAT_007` (`P05/P50/P95`) & `POPPR_SUB_014` (`LOW/MED/HIGH`) |
| **Bronze** | `meta_dimensions` / `meta_codelists` | 96 / 3,282 | Full-refresh overwrite | Parsed SDMX DSD dimension positions & canonical code labels |
| **Silver** | `excluded_indicators` | 5 | Full-refresh overwrite | Single-arm baseline indicators documented on `/method` |
| **Silver** | `hlfs_income` | 180 | Derived SQL view/table | Decoded HLFS weekly wage, transfer, and hourly earnings series (`2017–2026`) |
| **Silver** | `census_rates` | 53,400 | Derived SQL view/table | Paired numerators & `"Total stated"` denominators + RR3 `'S'` rule |
| **Silver** | `observations` | 61,033 | Pre-merge staging | Unified canonical schema across baseline + extended tiers |
| **Gold** | **`outcomes_mart`** | **61,033** | 12-column `OUTCOMES_MART_KEYS` | Canonical analytics & dashboard mart (`47,949` populated, `13,084` `'S'`) |
| **Gold** | **`disability_demand_projections`** | **2,235** | `(flow_id, geography, year, scenario, life_stage)` | `2023–2053` national stochastic & regional demand projections (`0` NULLs) |
| **Gold** | **`reconciliation_audit`** | **10** | Full-refresh audit | Automated cross-check of API pulls vs. published Whaikaha cells |

### 4.2 Canonical `gold/outcomes_mart` Schema

| Column | Arrow / Delta Type | Nullable | Contract & Semantics |
| :--- | :--- | :---: | :--- |
| `tier` | `string` | No | `'baseline'` (official Whaikaha CSV) or `'extended'` (Stats NZ SDMX API) |
| `provenance` | `string` | No | `'whaikaha_baseline_csv'` or `'stats_nz_sdmx:<FLOW_ID>'` |
| `indicator` | `string` | No | Canonical human-readable measure title (`61` distinct indicators) |
| `outcome_area` | `string` | No | `Education`, `Employment`, `Employment and education`, `Health`, `Housing`, `Justice`, `Vision and principles` |
| `measure_type` | `string` | No | `'Primary'` or `'Supporting'` |
| `source` | `string` | No | Originating survey/collection agency label |
| `geography` | `string` | No | `'New Zealand'`, one of `16` Regional Councils, or one of `4` Health Regions |
| `date` | `string` | No | Survey period (`'2023'`, `'2023/24'`, `'2025 Q2'`, `'2021-2024'`) |
| `collection_period` | `string` | No | `'1 year'`, `'Quarter'`, `'Census'`, `'3-year pooled'`, `'7-year pooled'`, etc. |
| `standardisation` | `string` | No | `'Age-standardised'` or `'Non-standardised'` |
| `age`, `ethnicity`, `gender` | `string` | No | Demographic slice labels (`'All'` when unstratified) |
| `category` | `string` | No | Measure sub-category (`'No category'`, `'Any offence'`, etc.) |
| `disability_status` | `string` | No | `'Disabled'` or `'Non-disabled'` |
| `unit` | `string` | No | `'Percentage'`, `'Median dollars'`, `'Hourly dollars'`, `'Average (mean)'` |
| `numerator_count` | `float64` | Yes | Observed RR3 count $y$ on Census rows; `NULL` on sample-survey rows |
| `denominator_count` | `float64` | Yes | `"Total stated"` count $n \ge 20$ on Census rows; `NULL` on surveys |
| `value` | `float64` | Yes | Published rate/dollar value; **`NULL` iff `suppression = 'S'`** |
| `low`, `high` | `float64` | Yes | Published 95% CI bounds on sample surveys; `NULL` on full Census |
| `suppression` | `string` | No | `'S'` when confidentialised (`6,368` `'c'` + `109` baseline) or $n < 20$ (`6,607`); `''` otherwise |

---

## 5. Automated Refresh, Validation Gates & CI/CD Lifecycle

```mermaid
sequenceDiagram
    participant Cron as GitHub Cron / Analyst
    participant SNZ as Stats NZ SDMX API
    participant Delta as Delta Lakehouse (v_k -> v_k+1)
    participant NB as notebooks/build/run_all.py
    participant Gate as verify_all.py + a11y_audit.py
    participant PR as Pull Request / GitHub Pages

    Cron->>SNZ: 1. Fetch DSD XML + Positional CSVs (etl.py --refresh)
    SNZ-->>Delta: 2. Overwrite Bronze -> SQL Silver -> ACID MERGE Gold + JSONs
    Delta->>NB: 3. Execute NB01, NB02, NB03 via pinned sys.executable kernel
    NB->>NB: 4. Extract 10 fresh PNGs + Build 793-formula .xlsx
    NB->>Gate: 5. Assert 0 cell errors, 31/31 Excel checks, 0 broken links
    Gate->>NB: 6. Render 8 standalone HTMLs + A4 PDFs -> app/public/reports/
    NB->>Gate: 7. Run tsc --noEmit, Node tests, next build & WCAG 2.2 AA audit
    alt Scheduled Refresh Workflow
      Gate->>PR: 8a. Open reviewable Pull Request with updated Lakehouse, PNGs, .xlsx & PDFs
    else Push / Merge to main
      Gate->>PR: 8b. Deploy static app/out bundle to GitHub Pages CDN
    end
```

### Verification Defence-in-Depth (5 Automated Gates)
1. **Pipeline & SQL Gate (`test_etl.py` / `test_lakehouse.py`):** Asserts Azure `storage_options` resolution, SDMX DSD XML parsing & 21-geography filtering, `baseline = 45` (`109` `'S'`), `extended = 16` (`21` geos), `value ∈ [0, 100]`, and NZHS/HLFS baseline reconciliation.
2. **Notebook Structural & Execution Gate (`verify_all.py`):** Asserts `0` error outputs, `0` unexecuted code cells, markdown commentary immediately following every code cell, 3-section summary structure, and `10/10` extracted PNG figures.
3. **Spreadsheet OpenXML & Mathematical Gate (`build_excel_validation.py` + `verify_all.py`):** Parses every worksheet XML for strict ECMA-376 row/column ordering, balanced formula parentheses, zero leading `=`, and `31/31` tolerance checks between live Excel formulas and notebook outputs.
4. **Frontend Type & Slice Gate (`tsc --noEmit` + `data.test.ts`):** Verifies every one of the `61` indicators resolves a valid default slice, URL query parameters (`?geo=...`) round-trip safely, and CSV exports include provenance and geography columns.
5. **WCAG 2.2 AA Contrast & DOM Gate (`a11y_audit.py`):** Computes exact relative luminance ratios directly from `Chart.tsx` and `globals.css` hex tokens and audits built static HTML for `<html lang="en-NZ">`, skip links, accessible SVG labels, form `<label for>`, and non-skipping `h1 → h2 → h3` hierarchy.

---

## 6. Security, Privacy & Threat Model

| Surface | Control Implemented |
| :--- | :--- |
| **API Credentials (`STATS_NZ_API_KEY`)** | Read strictly from environment variables or gitignored `.env.local` files; `.gitignore` blocks `.env` and `.env.*` at both repo root and `app/`. Scheduled CI uses GitHub Encrypted Secrets (never exposed to forks or logs) and degrades gracefully (`::notice::` no-op) if unset. |
| **Personal / Host Path Hygiene** | Automated pre-commit scan verifies `0` local filesystem usernames or `.ipython` sandbox `stderr` paths in `.ipynb`, `.py`, `.md`, and `.pdf` artifacts. |
| **Privacy & Confidentiality** | Ingests strictly aggregated public Crown statistics (`CC BY 4.0`). Upstream `'c'` confidentialised cells and small multi-code Census denominators ($n < 20$) are suppressed (`'S'`) in Silver SQL prior to Gold/JSON export. |
| **Web Runtime Attack Surface** | `output: "export"` serves static HTML/JS/JSON/PDF over HTTPS via GitHub Pages CDN—no server-side database, no user input persistence, and URL query parameters (`data.ts`) validate strictly against known dimension allowlists (`dims`). |

---

## 7. Phase 2 — Enterprise Adoption Blueprint for Whaikaha

This repository is structured so Whaikaha's internal data and analytics team can transition from an open-data prototype to an enterprise Crown monitoring platform **without rewriting SQL transformations, statistical models, or frontend components**:

### 7.1 Zero-Rewrite Cloud & Identity Lift (`Azure Data Lake Gen2` / `Fabric`)
1. **Storage Cutover:** Provision an ADLS Gen2 container (or Microsoft Fabric OneLake workspace) in `Australia East` / `New Zealand North` and set:
   ```env
   LAKEHOUSE_URI=abfss://outcomes@whaikahalakehouse.dfs.core.windows.net/nzds
   AZURE_USE_AZURE_CLI=true
   ```
   [`config.py`](../pipeline/nzds_pipeline/config.py) and [`lakehouse.py`](../pipeline/nzds_pipeline/lakehouse.py) already resolve `abfss://` URIs and pass Entra ID / Managed Identity credentials to `delta-rs` `object_store`.
2. **Orchestration:** Run `.github/workflows/scheduled-data-refresh.yml` via GitHub Enterprise / Azure DevOps Pipelines using Workload Identity Federation (`OIDC`, zero long-lived storage keys), or mount `lakehouse/` directly as shortcut tables inside Databricks / Microsoft Fabric.

### 7.2 Stats NZ IDI Microdata & Health NZ PPNHI Extensions
1. **Closing the `40/45` Age-Standardisation & Small-Sample Gap via IDI:**
   - Add `pipeline/nzds_pipeline/connectors/idi_cleared_csv.py` to ingest Stats NZ Confidentiality-Cleared Data Lab extracts (linking the 2023 Census disability indicator to MoE tertiary/school safety, MSD benefit/employment spells, MoJ victimisation, and Kāinga Ora / tenancy registers on the IDI Spine).
   - Apply direct age-standardisation (using the 2023 Census total NZ `5-year` age structure already stored in `bronze/stats_nz_age_prev_raw`) across all `40` currently unstandardised indicators, eliminating Simpson's age-confounding system-wide.
   - Test individual-level mediation of `disability × landlord_sector × dwelling_dampness` (resolving the ecological caveat in `NB03 §3`).
2. **Prospective Interrupted Time-Series (ITS) Evaluation of PPNHI (*Health Action 5*):**
   - Extend `NB03 §4` with a segmented Bayesian ITS regression on the quarterly HQSC primary-care and outpatient involvement series (`2020 Q3` baseline onward) stratified by Te Whatu Ora districts as **Patient Profile & National Health Index (PPNHI)** accessibility flags roll out across `2026–2030`.
3. **Sub-Regional Territorial Authority (`67` TAs) Hierarchical Shrinkage:**
   - Expand `TARGET_GEO_CODES_MAP` in `sdmx_metadata.py` from `21` regions to include Territorial Authorities and Auckland Local Boards, upgrading `NB02` Model 1 from plug-in Empirical Bayes to full hyperprior integration over $(\alpha_0, \beta_0)$ so small rural districts publish shrinkage-stabilised rates with calibrated credible intervals.

### 7.3 Te Tiriti, Wai 2575 & Disability Data Governance Controls
- **Māori Data Sovereignty (*Te Mana Raraunga* & *Wai 2575*):** Co-govern indicator definitions, life-stage benchmarks (`15–29`, `30–64`, `65+`), and whānau-level housing metrics alongside Whaikaha's Māori partnerships team and the Data Iwi Leaders Group; surface strengths-based cultural connectedness (`te reo Māori`, papakāinga tenure) alongside deficit gaps.
- **Pacific Data Sovereignty (*‘Atoatoali’o*):** Maintain distinct Pacific ethnic disaggregation (never collapsing Pacific peoples into `"Other"` or `"Non-Māori"`), pairing national multi-year pooling with metropolitan (`Auckland`, `Wellington`) deep-dives where sample precision is high.
- **UNCRPD Article 31 & Disabled-Led Co-Design:** Treat `npm run lint:a11y`, plain-English report explainers, NZSL indicator visibility, and downloadable open formats (`.csv`, `.xlsx`, accessible HTML, A4 PDF) as permanent release gates.
