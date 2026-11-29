# Feature Specification: Hybrid Multi-Source Data Pipeline (Python + SQL)

**Feature Branch**: `002-hybrid-data-pipeline`  
**Created**: 2026-11-24  
**Status**: Draft  
**Input**: Hybrid multi-source ingestion and reconciliation pipeline using Python and SQL (`sqlite3` only, no DuckDB).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - SQLite Staging & Canonical Baseline Ingestion (Priority: P1)

As a data engineer, I want the pipeline to load the Whaikaha baseline CSV and upstream agency extracts into a relational SQLite staging database (`pipeline/staging.db`) using explicit SQL schemas so that all transformations, deduplication, and dashboard JSON generation are reproducible and auditable in pure Python + SQL.

**Why this priority**: Establishes the Python + SQL foundation that replaces ad-hoc script filtering with a structured, relational staging and mart layer.

**Independent Test**: Run `npm run data` (or `python -m pipeline.run`) offline; verify `pipeline/staging.db` is created via `schema.sql`, `indicators.json` and `rows.json` match the 45 indicators / 7,344 rows / 109 suppressed / 5 excluded invariants, and `npm test` + `npm run test:etl` pass.

**Acceptance Scenarios**:

1. **Given** the Whaikaha baseline CSV, **When** `python -m pipeline.run` executes, **Then** raw rows are staged into SQLite (`stg_observations`), normalized into `mart_observations` via SQL, and exported to `src/data/indicators.json` and `src/data/rows.json`.
2. **Given** the existing test invariants (`45` indicators, `5` excluded, `109` suppressed, `7,344` rows), **When** the SQL pipeline completes, **Then** all invariants remain identical to the baseline.

---

### User Story 2 - Pluggable Agency Connectors & Offline Cache Replay (Priority: P1)

As a maintainer, I want pluggable connectors for **Ministry of Health (NZHS CSV)** and **Stats NZ (Aotearoa Data Explorer SDMX REST API)** that cache raw upstream payloads in `pipeline/raw_cache/` so that `npm run data` runs deterministically offline by default and `--refresh` fetches live data when network/API keys are available.

**Why this priority**: Demonstrates real multi-source ingestion across two contrasting government data patterns (flat CSV vs. SDMX REST API) without breaking offline/CI determinism.

**Independent Test**: Run `python -m pipeline.run` offline against `pipeline/raw_cache/` fixtures; verify both NZHS and Stats NZ connectors parse, normalize into the canonical schema, and stage into `stg_upstream`. Run unit tests mocking HTTP responses for `--refresh`.

**Acceptance Scenarios**:

1. **Given** cached NZHS CSV and Stats NZ SDMX-CSV responses in `pipeline/raw_cache/`, **When** the pipeline runs without `--refresh`, **Then** it ingests both upstream sources without making network calls.
2. **Given** `--refresh` is passed and `STATS_NZ_API_KEY` (for `Ocp-Apim-Subscription-Key`) is configured, **When** the Stats NZ connector runs, **Then** it queries `https://api.data.stats.govt.nz/rest/` and updates `pipeline/raw_cache/`.
3. **Given** `--refresh` is passed without `STATS_NZ_API_KEY` or when offline, **When** the connector runs, **Then** it logs a clear warning and falls back gracefully to cached data rather than crashing the build.

---

### User Story 3 - SQL Reconciliation, Provenance Manifest & `/method` Surface (Priority: P2)

As an analyst or interviewer, I want SQL-driven reconciliation between the Whaikaha baseline and upstream agency sources (logged in `src/data/manifest.json`) and surfaced on `/method` so that every source's provenance, verification status, and any drift are transparent.

**Why this priority**: Closes the loop between data engineering and the user-facing transparency page.

**Independent Test**: Run the pipeline, inspect `src/data/manifest.json` for per-source row counts and reconciliation drift counts, and visit `/method` to verify the provenance table renders all 12 sources and their status.

**Acceptance Scenarios**:

1. **Given** `stg_observations` (baseline) and `stg_upstream` (NZHS + Stats NZ) in SQLite, **When** `reconcile.sql` executes, **Then** it computes exact matches, rounding/value differences, and upstream-only newer periods, writing a summary to `src/data/manifest.json`.
2. **Given** `src/data/manifest.json` exists, **When** `/method` renders, **Then** it displays a **Source provenance & reconciliation** table listing all 12 sources, their verification mode (`Baseline CSV` vs. `Baseline + Upstream verified`), and reconciliation status.

---

### Edge Cases

- What happens when `STATS_NZ_API_KEY` is missing during `--refresh`? The Stats NZ connector records status `"skipped_missing_key"` in `manifest.json` and falls back to the local cache.
- What happens when an upstream cell differs from the Whaikaha baseline CSV by <= 0.1 (rounding) vs > 0.1 (revision)? `reconcile.sql` classifies rounding vs. material drift while keeping the Whaikaha baseline authoritative for baseline periods.
- What happens if `pipeline/staging.db` already exists from a prior run? Each run rebuilds tables cleanly (`DROP TABLE IF EXISTS` / `CREATE TABLE`) so runs are idempotent.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The pipeline MUST use Python (`sqlite3` + `pandas`/stdlib) and `.sql` files only — zero DuckDB or external database dependencies.
- **FR-002**: `pipeline/schema.sql` MUST define `stg_observations`, `stg_upstream`, `excluded_indicators`, and `reconciliation_results` tables in SQLite.
- **FR-003**: `pipeline/sources/` MUST implement a shared `SourceAdapter` contract with three adapters: `whaikaha_csv.py`, `moh_nzhs.py`, and `stats_nz_sdmx.py`.
- **FR-004**: `pipeline/raw_cache/` MUST store cached upstream payloads so `npm run data` is 100% deterministic offline; `--refresh` MUST support live fetching (with `Ocp-Apim-Subscription-Key` from `STATS_NZ_API_KEY` for Stats NZ).
- **FR-005**: `pipeline/reconcile.sql` MUST compare overlapping baseline and upstream cells in SQL and output `src/data/manifest.json` with per-source provenance and drift counts.
- **FR-006**: `scripts/etl.py` MUST remain compatible (delegating to `pipeline.run`) so `npm run data` works seamlessly.
- **FR-007**: `src/app/method/page.tsx` MUST render the source provenance & reconciliation table from `src/data/manifest.json`.

### Key Entities

- **`stg_observations`**: Normalized baseline observations from Whaikaha CSV with `indicator`, `source`, `area`, `measure_type`, `gender`, `age`, `ethnicity`, `disability_status`, `category`, `standardisation`, `collection_period`, `date`, `unit`, `value`, `low`, `high`, `suppression`.
- **`stg_upstream`**: Normalized observations from live/cached agency connectors (`moh_nzhs`, `stats_nz_sdmx`) with `provenance` and `fetched_at`.
- **`manifest.json`**: Provenance and reconciliation summary consumed by `/method` and tests.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: `npm run data` runs offline end-to-end via Python + SQLite (`sqlite3`) and reproduces `45` indicators, `5` excluded, `109` suppressed, `7,344` rows.
- **SC-002**: `src/data/manifest.json` records provenance for all `12` sources and SQL reconciliation metrics for `Ministry of Health - NZHS` and `Stats NZ - HLFS`.
- **SC-003**: `python -m unittest` covers SQLite schema, both upstream adapters, reconciliation drift detection, and all existing ETL invariants.
- **SC-004**: `npm run typecheck`, `npm test`, and `npm run test:etl` all pass with 0 failures.
