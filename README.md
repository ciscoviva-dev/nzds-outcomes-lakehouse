# NZ Disability Strategy (2026–2030) — Automated Delta Lakehouse, Bayesian Analytics & Explorer

> **Disclaimer & Crown Data Attribution:** Independent open-source data-engineering and statistical prototype built on published **NZ Disability Strategy 2026–2030** baseline data and **Stats NZ Open Data (`CC BY 4.0`)**. Not an official publication of Whaikaha – Ministry of Disabled People. Code is licensed under **MIT** so public-sector teams can freely adopt, fork, or adapt any component.

- **Live WCAG 2.2 AA Explorer & Reports:** [`https://ciscoviva-dev.github.io/nzds-outcomes-lakehouse/`](https://ciscoviva-dev.github.io/nzds-outcomes-lakehouse/)
- **System & Statistical Design Document (`v2.0`):** [`docs/DESIGN.md`](./docs/DESIGN.md) ([A4 PDF](./notebooks/reports/pdf/SYSTEM_DESIGN_DOCUMENT.pdf))
- **Validation Guide (`Issues 1–7`):** [`notebooks/reports/00_biggest_issues_validation_guide.md`](./notebooks/reports/00_biggest_issues_validation_guide.md) ([A4 PDF](./notebooks/reports/pdf/00_biggest_issues_validation_guide.pdf))
- **Live 793-Formula Excel Audit Workbook:** [`notebooks/reports/nzds_calculations_validation.xlsx`](./notebooks/reports/nzds_calculations_validation.xlsx)

---

## End-to-End Architecture

```mermaid
flowchart LR
    subgraph Sources["Official Crown Sources"]
      CSV["Whaikaha Baseline CSV\n(45 Official Measures)"]
      SDMX["Stats NZ SDMX REST API\n(16 Extended + POPPR Series)"]
      NZHS["MOH NZHS Series"]
    end

    subgraph Lakehouse["Standalone Delta Lakehouse (delta-rs + ANSI SQL)"]
      B["Bronze\nRaw PyArrow / Delta"]
      S["Silver\nDecoded Labels, RR3 Rules\n('S' for n < 20)"]
      G["Gold\noutcomes_mart (v2, 61k rows)\ndisability_demand_projections"]
      B --> S --> G
    end

    subgraph Outputs["Automated Validation, Analytics & Delivery"]
      NB["3 Executed Notebooks\n(EDA, Bayesian, Strategy)"]
      XLS["793-Formula Excel Audit\n(31/31 Checks PASS)"]
      PDF["7 Standalone HTML & A4 PDFs"]
      WEB["Next.js 16 Static Explorer\n(WCAG 2.2 AA · GitHub Pages)"]
    end

    CSV --> B
    SDMX --> B
    NZHS --> B
    G --> NB --> XLS
    NB --> PDF
    G --> WEB
    PDF --> WEB
```

### Why This Architecture?
- **Zero-JVM Cloud Portability (`LAKEHOUSE_URI`):** Built on Python `deltalake` (`delta-rs` + embedded Rust DataFusion ANSI `.sql` transforms) and `pyarrow`. Runs locally on disk out of the box and lifts directly onto **Azure Data Lake Storage Gen2 (`abfss://`)**, Azure Databricks, or Microsoft Fabric OneLake via environment variables alone.
- **No API Key Needed to Run Locally:** The `5.9 MB` `pipeline/lakehouse/` Delta tables are committed so analysts can immediately run SQL queries, re-execute all notebooks, and rebuild the Excel/PDF validation pack offline.
- **Automated Refresh Without Drift:** When new Stats NZ releases arrive, `notebooks/build/run_all.py` re-executes all three notebooks, extracts fresh chart PNGs, rebuilds the 793-formula Excel workbook, asserts all 31 reconciliation checks (`verify_all.py`), and renders updated HTML + A4 PDFs.

---

## Validated Notebooks, Reports & Excel Audit Pack

| Deliverable |Executed Notebook | Technical & Stakeholder Report | A4 PDF |
| :--- | :--- | :--- | :--- |
| **Executive Index & Caveats** | *Cross-cuts NB01–NB03* | [00_biggest_issues_validation_guide.md](./notebooks/reports/00_biggest_issues_validation_guide.md) | [PDF](./notebooks/reports/pdf/00_biggest_issues_validation_guide.pdf) |
| **01 — Exploratory Data Analysis & Suppression Audit** | [01_nzds_exploratory_data_analysis.ipynb](./notebooks/01_nzds_exploratory_data_analysis.ipynb) | [01_eda_technical_report.md](./notebooks/reports/01_eda_technical_report.md) | [Report PDF](./notebooks/reports/pdf/01_eda_technical_report.pdf) · [Notebook PDF](./notebooks/reports/pdf/01_nzds_exploratory_data_analysis.pdf) |
| **02 — Bayesian Shrinkage, DiD & RR3 Uncertainty** | [02_bayesian_disparity_modelling.ipynb](./notebooks/02_bayesian_disparity_modelling.ipynb) | [02_bayesian_modelling_technical_report.md](./notebooks/reports/02_bayesian_modelling_technical_report.md) | [Report PDF](./notebooks/reports/pdf/02_bayesian_modelling_technical_report.pdf) · [Notebook PDF](./notebooks/reports/pdf/02_bayesian_disparity_modelling.pdf) |
| **03 — Wai 2575, Housing, PPNHI & 2051 Projections** | [03_strategy_deep_dives.ipynb](./notebooks/03_strategy_deep_dives.ipynb) | [03_strategy_deep_dives_technical_report.md](./notebooks/reports/03_strategy_deep_dives_technical_report.md) | [Report PDF](./notebooks/reports/pdf/03_strategy_deep_dives_technical_report.pdf) · [Notebook PDF](./notebooks/reports/pdf/03_strategy_deep_dives.pdf) |
| **Spreadsheet Formula Audit (`7` Tabs, `793` Formulas)** | — | [nzds_calculations_validation.xlsx](./notebooks/reports/nzds_calculations_validation.xlsx) | *Open in Excel / LibreOffice* |

---

## Quickstart

### 1. Run Verification, Notebooks, Excel & PDFs Locally (No API Key Needed)

```bash
# Install pipeline package + scientific stack in a virtual environment
python -m venv .venv
# Windows: .venv\Scripts\activate  |  macOS/Linux: source .venv/bin/activate
pip install -e ./pipeline jupyter nbformat nbclient nbconvert scipy numpy pandas matplotlib seaborn

# Run pipeline unit tests + rebuild notebooks, Excel, and A4 PDFs from committed Delta Lakehouse
python -m unittest app/scripts/test_etl.py
python notebooks/build/run_all.py
```

### 2. Run the WCAG 2.2 AA Next.js Dashboard Locally

```bash
cd app
npm install
npm test
npm run dev
```

### 3. Live Stats NZ API Refresh & Scheduled Automation

1. Copy [`pipeline/.env.example`](./pipeline/.env.example) to `pipeline/.env.local` and add a free subscription key from [`api.data.stats.govt.nz`](https://api.data.stats.govt.nz/).
2. Run `python app/scripts/etl.py --refresh && python notebooks/build/run_all.py`.
3. In GitHub (`Settings → Secrets and variables → Actions`), add `STATS_NZ_API_KEY` to enable [`.github/workflows/scheduled-data-refresh.yml`](./.github/workflows/scheduled-data-refresh.yml), which pulls fresh Stats NZ data monthly, re-executes and validates every notebook/Excel/PDF output, and opens a Pull Request for analyst review.

---

## Repository Structure

```text
├── .github/workflows/
│   ├── ci-deploy-pages.yml          # Push/PR test suite + PDF render + GitHub Pages deploy
│   └── scheduled-data-refresh.yml   # Monthly / manual Stats NZ API refresh -> automated PR
├── docs/
│   └── DESIGN.md                    # Canonical System Architecture & Statistical Design Doc (ADRs + Phase 2)
├── pipeline/                        # Standalone Python + Delta Lakehouse (bronze/silver/gold)
│   ├── nzds_pipeline/               # Connectors, ANSI SQL transforms, catalog & JSON exporter
│   ├── lakehouse/                   # Committed Delta tables (5.9 MB) for instant offline runs
│   └── tests/                       # Medallion schema, RR3 & reconciliation tests
├── notebooks/                       # Executed .ipynb notebooks + deterministic build suite
│   ├── build/                       # build_01..03.py, build_excel_validation.py, render_pdfs.py
│   └── reports/                     # Markdown reports (00–03), PNGs, A4 PDFs & 793-formula .xlsx
├── app/                             # Next.js 16 + React 19 + Tailwind v4 WCAG 2.2 AA explorer
└── specs/                           # Spec-Driven Development architecture specs (001–003)
```
