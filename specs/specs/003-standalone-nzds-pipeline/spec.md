# Feature Specification: Standalone NZDS Delta Lakehouse Pipeline & Extended Outcomes Explorer

**Feature Branch**: `003-standalone-nzds-pipeline`  
**Created**: 2026-11-25  
**Status**: Approved (Updated for Delta Lake)  
**Input**: Extract `pipeline/` into a standalone Python + Delta Lake Medallion (`bronze/silver/gold`) warehouse (`dashboard/pipeline/`) using `deltalake` (`delta-rs`) + built-in SQL `QueryBuilder` (cloud-ready for Azure Data Lake Storage Gen2 `abfss://`), auto-decode Stats NZ SDMX Data Structure Definitions & Codelists, ingest the curated ~8-table NZDS Expansion Pack with National + Regional Council + Health Region granularity, and surface conditional Geography filtering and provenance badges in `dashboard/app/`.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Cloud-Ready Delta Lake Medallion Package & SDMX Metadata Engine (Priority: P1)

As a data engineer, I want a standalone `dashboard/pipeline/` package (`pyproject.toml`, CLI `python -m nzds_pipeline`) backed by **Delta Lake** (`deltalake` + `pyarrow` + `QueryBuilder` ANSI SQL, zero Spark/JVM, zero DuckDB) and parameterized by `LAKEHOUSE_URI` (local `./lakehouse` or Azure Data Lake `abfss://...`) that automatically fetches, caches, and decodes Stats NZ SDMX Data Structure Definitions (DSDs) and Codelists via SQL joins.

**Why this priority**: Decouples the data warehouse from the frontend, gives ACID transactions + Delta time-travel (`version=N`) for official statistics revisions, and enables 1-variable migration to Azure Data Lake Storage Gen2 / Databricks / Microsoft Fabric.

**Independent Test**: Run `python -m nzds_pipeline run` from `dashboard/pipeline/` (both `--refresh` with `STATS_NZ_API_KEY` and offline cache replay); verify Delta tables (`_delta_log/` + Parquet) are created across `bronze/`, `silver/`, and `gold/`, time-travel version history is queryable, and `exports/*.csv` are generated cleanly.

**Acceptance Scenarios**:

1. **Given** `LAKEHOUSE_URI` defaults to `dashboard/pipeline/lakehouse` (and accepts `abfss://container@account.dfs.core.windows.net/...` + Azure `storage_options` via env vars), **When** `python -m nzds_pipeline sync --refresh` runs, **Then** it fetches SDMX DSD XMLs (`/rest/datastructure/STATSNZ/<FLOW_ID>?references=children`), caches them locally, and writes `bronze/meta_dimensions` and `bronze/meta_codelists` Delta tables.
2. **Given** cached SDMX structures and data files in `dashboard/pipeline/raw_cache/`, **When** `python -m nzds_pipeline run` executes offline (without `--refresh`), **Then** it builds `bronze/`, `silver/`, and `gold/` Delta tables via `QueryBuilder` `.sql` queries and exports CSV + dashboard JSON deterministically with zero network requests.

---

### User Story 2 - Curated NZDS Expansion Pack & Regional Census Gold Marts (Priority: P1)

As a senior data analyst, I want the pipeline to ingest the curated Stats NZ Expansion Pack—covering multi-year HLFS Income & Wages (`2017–2025`) and 2018/2023 Census cubes across Employment, Qualifications, Housing Dampness/Mould & Severe Housing Deprivation, Internet Access, NZSL/Te Reo, Māori/Iwi, and Rainbow—filtered to **National + 16 Regional Councils + Health Regions**, storing raw numerator and `"Total stated"` denominator counts in `silver/observations` to derive verified rates in `gold/outcomes_mart`.

**Why this priority**: Delivers the core analytical expansion (multi-year history, regional/health-region geography, and intersectional equity indicators) while keeping API pulls compact (`< 2 MB` per table).

**Independent Test**: Query `gold/outcomes_mart` and `gold/reconciliation_audit` Delta tables (and `exports/nzds_canonical_mart.csv`); verify HLFS multi-year series (`2017–2025`), Regional Council + Health Region Census slices, accurate `ROUND(100.0 * numerator / denominator, 1)` rates using `"Total stated"` denominators, preserved `'S'` suppression on confidentialised (`'c'`) cells, and SQL reconciliation against overlapping Whaikaha baseline figures.

**Acceptance Scenarios**:

1. **Given** Census SDMX dataflows (`CEN23_HAD_058`, `CEN23_HAD_026`, `CEN23_HAD_033`, `CEN23_HAD_050`, `CEN23_HOU_102`, `CEN23_HAD_043`, `CEN23_MAO_032` / `096`, `CEN23_HAD_034`), **When** the connector constructs SDMX data URLs, **Then** it filters the geography dimension using DSD codelist inspection to National + 16 Regional Councils + Health Regions so each response stays compact (`< 2 MB`).
2. **Given** Census count observations in `bronze/stats_nz_raw`, **When** `silver` and `gold` `.sql` transformations execute via `deltalake.QueryBuilder`, **Then** both `numerator_count` and `"Total stated"` `denominator_count` (excluding not-stated/unidentifiable per Stats NZ convention) are stored, percentages are computed to 1 decimal place, and confidentialised (`OBS_STATUS = 'c'`) cells remain `NULL` with `suppression = 'S'`.
3. **Given** `INC_INC_012` and `INC_INC_016` (HLFS Income & Earnings, `2017–2025`), **When** merged into `gold/outcomes_mart`, **Then** multi-year disabled vs. non-disabled income and wage series are available across 2017–2025 alongside `gold/reconciliation_audit` metrics against the 2025 Whaikaha baseline.

---

### User Story 3 - Conditional Geography Filter & Provenance Badges in Outcomes Explorer (Priority: P2)

As a dashboard user, I want to filter measures by **Geography** (defaulting to `New Zealand`, appearing only on measures with regional/health-region data) and see clear **Provenance badges** distinguishing official Whaikaha Baseline measures from Extended Stats NZ API series across browse lists, measure pages, URL deep-links, CSV exports, and `/method`.

**Why this priority**: Surfaces the new regional equity breakdowns and extended Stats NZ indicators directly in the accessible web UI without cluttering national-only baseline measures.

**Independent Test**: Open a national-only baseline measure (verify no Geography dropdown is shown) and a regional Census measure (verify Geography dropdown defaults to `New Zealand`, switches cleanly to Regional Councils / Health Regions, syncs `?geo=...` to URL, exports Geography in CSV, and passes `npm test` + `npm run typecheck`).

**Acceptance Scenarios**:

1. **Given** a measure that publishes regional or health-region observations, **When** a user opens `/measure/[id]`, **Then** a **Geography** `<select>` appears in the filter rail defaulting to `New Zealand`, syncs non-default selections (`?geo=...`) to the URL, and updates the chart, headline summary, table, and CSV export.
2. **Given** a measure that only publishes national observations (`geographies.length === 1`), **When** a user opens `/measure/[id]`, **Then** no Geography dropdown is rendered (matching the existing `Standardisation` pattern).
3. **Given** the catalogue includes both the 45 Whaikaha Baseline measures and Extended Stats NZ API measures, **When** viewing `/`, `/area/[slug]`, `/measure/[id]`, or `/method`, **Then** each measure displays a clear provenance tier (`Whaikaha baseline` vs. `Extended · Stats NZ API`) while preserving all 45 baseline measures and their exact national figures.

---

### Edge Cases

- What happens if an SDMX table has no Geography dimension (e.g., `INC_INC_012` or `CEN23_HOU_102` NZ total)? Its canonical geography defaults to `"New Zealand"`.
- What happens when a regional Census slice has a confidentialised numerator (`OBS_STATUS = 'c'`) or zero `"Total stated"` denominator? `value` is `NULL` and `suppression = 'S'`; it is omitted from charts rather than plotted as zero, and counted in `suppressed`.
- What happens when migrating from local disk to Azure Data Lake Storage Gen2? Setting `LAKEHOUSE_URI=abfss://<container>@<account>.dfs.core.windows.net/nzds` and `AZURE_STORAGE_ACCOUNT_KEY` / `AZURE_USE_AZURE_CLI=true` routes all `DeltaTable` reads, writes, and `QueryBuilder` SQL queries directly to ADLS Gen2 without code changes.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Extract the pipeline to `dashboard/pipeline/` (`pyproject.toml`, `nzds_pipeline/` package) using **Python + Delta Lake (`deltalake` 1.6+, `pyarrow`, `deltalake.QueryBuilder` ANSI SQL) and `.sql` files only** (no Spark/JVM, no DuckDB).
- **FR-002**: Support configurable `LAKEHOUSE_URI` (defaulting to `./lakehouse`, supporting `abfss://` for Azure Data Lake Storage Gen2 via `storage_options`) and expose CLI commands `python -m nzds_pipeline sync [--refresh]`, `transform`, `reconcile`, `export`, `history <table>`, and `run [--refresh]`.
- **FR-003**: Implement an SDMX DSD & Codelist loader that fetches and caches `/rest/datastructure/STATSNZ/...` XML metadata into `bronze/meta_dimensions` and `bronze/meta_codelists` Delta tables and maps codes to canonical NZDS dimensions via SQL lookup joins.
- **FR-004**: Ingest the curated Stats NZ Expansion Pack (`INC_INC_012`, `INC_INC_016`, `CEN23_HAD_058`, `CEN23_HAD_026`, `CEN23_HAD_033`, `CEN23_HAD_050`, `CEN23_HOU_102`, `CEN23_HAD_043`, `CEN23_MAO_032` / `096`, `CEN23_HAD_034`) filtered to National + 16 Regional Councils + Health Regions, cached under `dashboard/pipeline/raw_cache/`.
- **FR-005**: Build Medallion `silver/observations` and `gold/outcomes_mart` Delta tables storing `numerator_count` and `"Total stated"` `denominator_count`, computing `ROUND(100.0 * numerator_count / denominator_count, 1)`, preserving confidentialised (`'c'`) cells as `suppression = 'S'`, using ACID `DeltaTable.merge()` upserts, and exporting `dashboard/pipeline/exports/nzds_canonical_mart.csv`.
- **FR-006**: Add `geography` (index-encoded in `rows.json` `dims.geos`, defaulting to `"New Zealand"`) and `tier` (`"baseline" | "extended"`) to `indicators.json` and `src/lib/data.ts`.
- **FR-007**: Update `MeasureDashboard.tsx`, `MeasureSearch.tsx`, `/area/[slug]`, and `/method` to support conditional Geography filtering (`?geo=...` URL sync + CSV export column), provenance badges, and Lakehouse Delta table version metadata.
- **FR-008**: Maintain automated Python `unittest` and Node `node --test` suites verifying DSD decoding, SQL transformations, rate calculation, suppression handling, baseline parity, and non-empty `defaultFilter` slices across 100% of baseline and extended indicators.

### Key Entities

- **Medallion Lakehouse (`LAKEHOUSE_URI/{bronze,silver,gold}/`)**:
  - `bronze/whaikaha_baseline`, `bronze/stats_nz_raw`, `bronze/moh_nzhs_raw`, `bronze/meta_dimensions`, `bronze/meta_codelists`
  - `silver/observations`, `silver/excluded_indicators`
  - `gold/outcomes_mart`, `gold/reconciliation_audit`
- **`nzds_canonical_mart.csv` (`dashboard/pipeline/exports/`)**: Flat analytical export of `gold/outcomes_mart`.
- **Extended JSON Bundle (`dashboard/app/src/data/`)**: Compact `indicators.json`, `rows.json` (with `geography` dimension), and `manifest.json` (including Delta table versions) consumed by the Next.js app.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: `python -m nzds_pipeline run --refresh` pulls live DSDs and filtered data for the curated Stats NZ Expansion Pack (`< 2 MB` per Census table) and writes ACID `bronze/`, `silver/`, and `gold/` Delta tables (`_delta_log/` + Parquet); offline replay (`python -m nzds_pipeline run`) completes deterministically with zero network calls.
- **SC-002**: All 45 official Whaikaha baseline indicators retain their exact national baseline figures and `109` baseline suppressed count, while extended indicators add `2017–2025` HLFS history and `National + 16 Regional Councils + Health Regions` Census breakdowns.
- **SC-003**: 100% of baseline and extended indicators resolve non-empty default slices in `npm test`, and all Python (`unittest`) and TypeScript (`tsc --noEmit`) checks pass with 0 errors.
