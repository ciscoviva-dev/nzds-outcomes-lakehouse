# Implementation Plan: Standalone NZDS Delta Lakehouse Pipeline & Extended Outcomes Explorer

**Branch**: `003-standalone-nzds-pipeline` | **Date**: 2026-11-25 | **Spec**: [spec.md](file:///<repo-root>/app/.specify/specs/003-standalone-nzds-pipeline/spec.md)  
**Input**: Feature specification from `.specify/specs/003-standalone-nzds-pipeline/spec.md`

## Summary

Build a standalone, cloud-portable **Python + Delta Lake** Medallion pipeline in `dashboard/pipeline/` (`nzds_pipeline`) powered by `deltalake` (`delta-rs` 1.6.2) + `pyarrow` + `deltalake.QueryBuilder` (ANSI SQL, zero Spark/JVM, zero DuckDB):
1. **Cloud-Ready Storage Abstraction (`config.py`, `lakehouse.py`)**: All reads, writes, ACID `merge()` upserts, and SQL `QueryBuilder` executions target `${LAKEHOUSE_URI}/{bronze,silver,gold}/<table>` — working identically against local `./lakehouse` on disk or Azure Data Lake Storage Gen2 (`abfss://container@account.dfs.core.windows.net/...`) via Azure `storage_options`.
2. **Automated SDMX Metadata & Filtered Ingestion (`connectors/stats_nz_sdmx.py`, `catalog.py`)**: Fetches and caches SDMX Data Structure Definitions (`/rest/datastructure/STATSNZ/<FLOW_ID>?references=children`), populates `bronze/meta_dimensions` and `bronze/meta_codelists`, constructs geography-filtered SDMX data URLs (National + 16 Regional Councils + Health Regions only, `< 2 MB` per table), and ingests the curated ~8-table NZDS Expansion Pack (`INC_INC_012`, `INC_INC_016`, `CEN23_HAD_058`, `CEN23_HAD_026`, `CEN23_HAD_033`, `CEN23_HAD_050`, `CEN23_HOU_102`, `CEN23_HAD_043`, `CEN23_MAO_032` / `096`, `CEN23_HAD_034`).
3. **Medallion `.sql` Transformations (`sql/silver_observations.sql`, `sql/gold_outcomes_mart.sql`, `sql/gold_reconciliation.sql`)**: Decodes raw SDMX codes via SQL joins against `bronze/meta_codelists`, calculates Census percentages from `"Total stated"` denominators (`ROUND(100.0 * numerator / denominator, 1)`), preserves confidentialised (`'c'`) cells as `suppression = 'S'`, merges into `gold/outcomes_mart` with Delta version tracking, and exports `exports/nzds_canonical_mart.csv` + `dashboard/app/src/data/{indicators,rows,manifest}.json`.
4. **Next.js Outcomes Explorer Upgrades (`dashboard/app/`)**: Adds index-encoded `geography` (`dims.geos`, defaulting to `"New Zealand"`, shown conditionally in `MeasureDashboard.tsx` when `indicator.geographies.length > 1`) and `tier` (`"baseline" | "extended"`) provenance badges across `/`, `/area/[slug]`, `/measure/[id]`, CSV downloads, and `/method`.

## Technical Context

**Language/Version**: Python 3.12 (`deltalake` 1.6.2, `pyarrow`, `pandas`, stdlib `urllib` / `xml.etree.ElementTree`), TypeScript 5 / React 19 / Next.js 16.2.4  
**Primary Dependencies**: `deltalake` (includes built-in Rust DataFusion `QueryBuilder` SQL engine), `pyarrow`, `pandas` — all verified installed locally; zero DuckDB, zero Spark/JVM  
**Storage**: Delta Lake Medallion tables (`_delta_log/*.json` + Parquet) at `LAKEHOUSE_URI` (local `dashboard/pipeline/lakehouse/` or `abfss://` ADLS Gen2), local raw HTTP cache (`dashboard/pipeline/raw_cache/`), static JSON bundle (`dashboard/app/src/data/*.json`)  
**Testing**: `python -m unittest` (testing SDMX XML parsing, SQL `QueryBuilder` transformations, rate/denominator math, and reconciliation), `node --experimental-strip-types --test src/lib/data.test.ts`, `tsc --noEmit`  
**Target Platform**: Local CLI / GitHub Actions / Azure Functions / Azure Databricks / Microsoft Fabric  
**Constraints**:
- Preserve exact baseline figures for all 45 Whaikaha indicators (`109` baseline suppressed cells, `5` excluded single-arm measures).
- Keep every Census SDMX pull `< 2 MB` via SDMX URL dimension filtering.
- Note on Windows Sandbox: Rust `object_store`'s Win32 hardlink/rename syscall (`SetFileInformationByHandle`) on local disk requires running local `write_deltalake` commands outside the restricted Windows sandbox token (while `QueryBuilder` SQL unit tests can register Arrow tables directly in sandboxed tests).

## Constitution Check

- [x] **WCAG 2.2 Level AA by Construction**: Conditional Geography `<select>` reuses the accessible `<label>` + native `<select>` pattern in `MeasureDashboard.tsx` and announces slice updates via `aria-live="polite"`; provenance badges meet 4.5:1 text contrast.
- [x] **Statistical Fidelity**: Census percentages use explicit `"Total stated"` denominators (excluding unidentifiable/not-stated); `'c'` confidentialised cells become `NULL` + `suppression = 'S'`; Census full-enumeration counts do not fabricate synthetic 95% CIs.
- [x] **Static, Self-Contained Delivery**: `nzds_pipeline export` pre-renders compact index-encoded static JSON (`indicators.json`, `rows.json`, `manifest.json`) for `dashboard/app/`; zero runtime backend calls.
- [x] **Citable, Reproducible Outputs**: `?geo=...` syncs to URL query parameters, CSV exports include `Geography` and `Provenance`, and `manifest.json` records exact Delta table versions (`version`) for time-travel reproducibility.
- [x] **Strict Type & Data Integrity**: `tsc --noEmit`, `node --test`, and Python `unittest` suites verify every indicator and transformation.

## Project Structure

```text
dashboard/
├── pipeline/                              # Standalone Cloud-Ready Delta Lakehouse Package
│   ├── pyproject.toml                     # Package metadata & `nzds-pipeline` CLI script
│   ├── README.md                          # Local & Azure ADLS Gen2 (`abfss://`) deployment guide
│   ├── raw_cache/                         # Cached SDMX DSD XMLs, filtered SDMX CSVs, NZHS CSV
│   ├── lakehouse/                         # Default local LAKEHOUSE_URI (gitignored)
│   │   ├── bronze/                        # whaikaha_baseline, stats_nz_raw, moh_nzhs_raw, meta_dimensions, meta_codelists
│   │   ├── silver/                        # observations, excluded_indicators
│   │   └── gold/                          # outcomes_mart, reconciliation_audit
│   ├── exports/
│   │   └── nzds_canonical_mart.csv        # Flat analytical CSV export from gold/outcomes_mart
│   ├── nzds_pipeline/
│   │   ├── __init__.py
│   │   ├── __main__.py                    # CLI: sync, transform, reconcile, export, history, run
│   │   ├── config.py                      # LAKEHOUSE_URI, Azure storage_options, .env loader
│   │   ├── lakehouse.py                   # DeltaTable read/write/merge/history + QueryBuilder SQL runner
│   │   ├── catalog.py                     # Declarative specs for the ~8 Stats NZ Expansion Pack tables
│   │   ├── sql/
│   │   │   ├── silver_census_rates.sql    # Joins raw SDMX codes + meta_codelists, pairs numerators & Total stated denominators
│   │   │   ├── silver_hlfs_income.sql     # Decodes INC_INC_012 & INC_INC_016 multi-year (2017–2025) series
│   │   │   ├── gold_outcomes_mart.sql     # Unions Whaikaha baseline + extended series with provenance tier
│   │   │   └── gold_reconciliation.sql    # Audits overlapping Stats NZ & NZHS cells against Whaikaha baseline
│   │   └── connectors/
│   │       ├── __init__.py
│   │       ├── sdmx_metadata.py           # Parses SDMX DSD & Codelist XMLs; builds filtered geo keys
│   │       ├── stats_nz_sdmx.py           # Pulls DSDs + filtered CSVs for catalog.py tables
│   │       ├── moh_nzhs.py                # Ministry of Health NZHS CSV connector
│   │       └── whaikaha_csv.py            # Canonical Whaikaha baseline CSV loader
│   └── tests/
│       └── test_lakehouse.py              # Unit tests for DSD XML decoding, SQL rate math, and exports
└── app/                                   # Next.js 16 Outcomes Explorer
    ├── scripts/
    │   ├── etl.py                         # Delegates `npm run data` to `dashboard/pipeline`
    │   └── test_etl.py                    # Verifies exported JSON bundle & invariants
    └── src/
        ├── data/                          # Generated indicators.json, rows.json, manifest.json
        ├── lib/
        │   ├── data.ts                    # Adds `geographies`, `tier`, `dims.geos`, `?geo=` sync, CSV Geography col
        │   └── data.test.ts               # Tests all baseline + extended indicators & Geography round-trips
        ├── components/
        │   ├── MeasureDashboard.tsx       # Conditional Geography select + Provenance badge
        │   └── MeasureSearch.tsx          # Search by tier/geography + Provenance badge
        └── app/
            ├── page.tsx                   # Baseline + Extended counts & badges
            ├── area/[slug]/page.tsx       # Provenance & regional availability badges per measure
            └── method/page.tsx            # Delta Lakehouse Medallion provenance, table versions & reconciliation
```

## Technical Design Details

### 1. Cloud-Portable Delta Lake Engine (`config.py`, `lakehouse.py`)
- **`LAKEHOUSE_URI`**: Defaults to `dashboard/pipeline/lakehouse`. If set to `abfss://<container>@<account>.dfs.core.windows.net/<prefix>`, `config.py` automatically builds `storage_options` from `AZURE_STORAGE_ACCOUNT_NAME`, `AZURE_STORAGE_ACCOUNT_KEY`, `AZURE_CLIENT_ID` / `AZURE_TENANT_ID` / `AZURE_CLIENT_SECRET`, or `AZURE_USE_AZURE_CLI="true"`.
- **SQL Execution (`lakehouse.py`)**: Wraps `deltalake.QueryBuilder`:
  ```python
  qb = QueryBuilder()
  for alias, dt in tables.items():
      qb.register(alias, dt)
  arrow_table = pa.table(qb.execute(sql_text))
  ```
- **Idempotent Upserts & Time Travel**: `gold/outcomes_mart` uses `dt.merge(source, predicate=..., source_alias="s", target_alias="t").when_matched_update_all().when_not_matched_insert_all().execute()` so repeated runs create clean, auditable Delta versions inspectable via `python -m nzds_pipeline history gold/outcomes_mart`.

### 2. Automated SDMX DSD Decoding & Geo Filtering (`sdmx_metadata.py`, `catalog.py`)
- For each flow in `catalog.py` (`INC_INC_012`, `INC_INC_016`, `CEN23_HAD_058`, `CEN23_HAD_026`, `CEN23_HAD_033`, `CEN23_HAD_050`, `CEN23_HOU_102`, `CEN23_HAD_043`, `CEN23_MAO_032`, `CEN23_HAD_034`):
  1. Fetch `/rest/datastructure/STATSNZ/<FLOW_ID>?references=children` (cached in `raw_cache/dsd_<FLOW_ID>.xml`).
  2. Extract ordered dimension positions `(pos, dim_id, codelist_id)` into `bronze/meta_dimensions` and `(codelist_id, code, label)` into `bronze/meta_codelists`.
  3. Identify the Geography dimension codelist (if present) and select codes matching **New Zealand total**, the **16 Regional Councils**, and **Health Regions** (excluding ~2,200 SA2s and ~88 TALBs), constructing the exact positional SDMX filter path `/rest/data/STATSNZ,<FLOW_ID>,1.0/<dim1>.<geo1+geo2+...>.<dimN>?format=csv`.

### 3. Curated Indicator Definitions (`catalog.py` + `sql/`)
- **Extended Multi-Year HLFS (`2017–2025`)**:
  - *Median weekly income from wages and salaries* (`INC_INC_012`, extends 2025 baseline back to 2017)
  - *Median weekly government transfer income* (`INC_INC_012`, 2017–2025)
  - *Median hourly earnings from wages and salaries* (`INC_INC_016`, 2017–2025)
- **Extended Regional + Intersectional Census (`2018 & 2023`, National + 16 Regions + Health Regions)**:
  - *Employment rate (Census)* (`CEN23_HAD_058`: Employed / Total stated labour force status)
  - *Bachelor's degree or higher (Census regional)* (`CEN23_HAD_026`: Level 7+ / Total stated)
  - *Te reo Māori or NZ Sign Language speakers* (`CEN23_HAD_033`: NZSL & te reo / Total stated)
  - *Living in damp dwellings (Census regional)* (`CEN23_HAD_050`: Always or sometimes damp / Total stated)
  - *Severe housing deprivation (homelessness) rate* (`CEN23_HOU_102`, 2018 & 2023)
  - *Household internet access* (`CEN23_HAD_043`: Internet access / Total stated, 2023)
  - *Disability prevalence among Māori descent population (regional)* / *by Rainbow LGBTIQ+ status* (`CEN23_MAO_032`, `CEN23_HAD_034`)

### 4. Compact Row Encoding with Geography (`data.ts`)
- Extend `Row` tuple in `rows.json` with index `13` (`geo` index into `dims.geos`, where `"New Zealand"` is index `0`):
  `[indicator, date, age, eth, gender, status, value, low, high, std, cat, period, source, geo]`
- `Indicator` gains `geographies: string[]` and `tier: "baseline" | "extended"`.
- `defaultFilter` defaults `geography` to `"New Zealand"` (when present), keeping every existing baseline measure's initial view 100% unchanged while enabling regional slicing where available.

## Complexity Tracking

*No Constitution violations. Uses already-installed `deltalake 1.6.2` + `pyarrow` with pure `.sql` transformations via `deltalake.QueryBuilder`.*
