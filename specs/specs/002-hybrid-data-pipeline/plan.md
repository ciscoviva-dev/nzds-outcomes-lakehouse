# Implementation Plan: Hybrid Multi-Source Data Pipeline (Python + SQL)

**Branch**: `002-hybrid-data-pipeline` | **Date**: 2026-11-24 | **Spec**: [spec.md](file:///<repo-root>/app/.specify/specs/002-hybrid-data-pipeline/spec.md)  
**Input**: Feature specification from `.specify/specs/002-hybrid-data-pipeline/spec.md`

## Summary

Implement a relational Python + SQLite (`sqlite3` + `.sql` files, zero DuckDB) ingestion and reconciliation pipeline under `pipeline/`:
1. **SQL Staging & Mart (`pipeline/schema.sql`, `pipeline/reconcile.sql`)**: Stage Whaikaha baseline observations (`stg_observations`) and upstream agency observations (`stg_upstream`) into `pipeline/staging.db`, compute SQL-based cell reconciliation (`reconciliation_results`), and export `indicators.json`, `rows.json`, and `manifest.json`.
2. **Pluggable Connectors (`pipeline/sources/`)**: Define a shared `SourceAdapter` protocol and implement `whaikaha_csv.py`, `moh_nzhs.py` (Ministry of Health NZHS CSV), and `stats_nz_sdmx.py` (Stats NZ Aotearoa Data Explorer SDMX REST API) with deterministic offline replay from `pipeline/raw_cache/` and live `--refresh` support.
3. **Provenance Surface (`/method`)**: Expose `manifest.json` via `src/lib/data.ts` and render a **Source provenance & reconciliation** table on `/method`.

## Technical Context

**Language/Version**: Python 3 (`sqlite3`, `urllib.request`, `csv`, `json`, `pandas`, `unittest`), TypeScript 5 / Next.js 16.2.4  
**Primary Dependencies**: Python stdlib (`sqlite3`, `urllib`) + existing `pandas` (no DuckDB, no new npm/pip dependencies)  
**Storage**: Ephemeral/rebuildable SQLite (`pipeline/staging.db`), local raw cache (`pipeline/raw_cache/`), static JSON outputs (`src/data/indicators.json`, `src/data/rows.json`, `src/data/manifest.json`)  
**Testing**: `python -m unittest scripts/test_etl.py pipeline/test_pipeline.py`, `node --experimental-strip-types --test src/lib/data.test.ts`, `tsc --noEmit`  
**Constraints**: 100% deterministic offline execution by default; graceful fallback on missing `STATS_NZ_API_KEY` or network failure during `--refresh`; preserve exact baseline dashboard invariants (`45` indicators, `5` excluded, `109` suppressed, `7,344` rows).

## Constitution Check

- [x] **WCAG 2.2 Level AA by Construction**: New provenance table on `/method` uses existing `table.data` styles (verified 5.24:1 header contrast, semantic `<caption>` and `<th scope="col">`).
- [x] **Statistical Fidelity**: Whaikaha baseline CSV remains authoritative for baseline periods; `reconcile.sql` logs rounding vs. material drift without overwriting or interpolating baseline cells.
- [x] **Static, Self-Contained Delivery**: `manifest.json` is generated at build/ETL time and bundled statically; runtime app makes zero external requests.
- [x] **Citable, Reproducible Outputs**: Every source's provenance, fetch mode (`cache` / `live` / `baseline`), and reconciliation counts are recorded in `manifest.json`.
- [x] **Strict Type & Data Integrity**: SQLite `CHECK` / `NOT NULL` constraints enforce schema contracts; unit tests cover adapters, SQL reconciliation, and dashboard invariants.

## Project Structure

```text
dashboard/app/
├── pipeline/
│   ├── __init__.py
│   ├── schema.sql                  # SQLite DDL: stg_observations, stg_upstream, excluded_indicators, reconciliation_results
│   ├── reconcile.sql               # SQL reconciliation between stg_observations and stg_upstream
│   ├── run.py                      # CLI entrypoint (--refresh), orchestrates adapters -> SQLite -> JSON exports
│   ├── test_pipeline.py            # Unit & SQL integration tests
│   ├── raw_cache/
│   │   ├── moh_nzhs_sample.csv     # Cached NZHS slice for deterministic offline replay
│   │   └── stats_nz_hlfs.csv       # Cached Stats NZ SDMX-CSV slice for deterministic offline replay
│   └── sources/
│       ├── __init__.py
│       ├── base.py                 # SourceAdapter protocol, Observation dataclass, FetchResult
│       ├── whaikaha_csv.py         # Canonical baseline CSV adapter
│       ├── moh_nzhs.py             # Ministry of Health NZHS CSV adapter
│       └── stats_nz_sdmx.py        # Stats NZ ADE SDMX REST API adapter (Ocp-Apim-Subscription-Key)
├── scripts/
│   └── etl.py                      # Thin wrapper calling pipeline.run.main() (keeps slug/date_key compatibility)
└── src/
    ├── data/
    │   ├── indicators.json
    │   ├── rows.json
    │   └── manifest.json           # Generated provenance & reconciliation report
    ├── lib/data.ts                 # Export manifest alongside indicators/rows
    └── app/method/page.tsx         # Render Source provenance & reconciliation table
```

## Technical Design Details

### 1. SQL Schema & Reconciliation (`pipeline/schema.sql`, `pipeline/reconcile.sql`)
- `stg_observations`: Stores all raw Whaikaha CSV rows with `is_both_arms` and `is_suppressed` flags.
- `stg_upstream`: Stores normalized observations from `moh_nzhs` and `stats_nz_sdmx` (`source_id`, `source_name`, `indicator`, `age`, `ethnicity`, `gender`, `disability_status`, `standardisation`, `category`, `collection_period`, `date`, `value`, `low`, `high`, `provenance`).
- `reconciliation_results`: Populated by `reconcile.sql` joining `stg_observations` and `stg_upstream` on `(source, indicator, age, ethnicity, gender, disability_status, date)` and classifying:
  - `'exact'` (`ABS(base_val - up_val) < 0.05`)
  - `'rounding'` (`ABS(base_val - up_val) <= 0.15`)
  - `'drift'` (`ABS(base_val - up_val) > 0.15`)
  - `'upstream_only'` (newer periods or slices present in upstream but not in baseline CSV)

### 2. Source Adapters (`pipeline/sources/`)
- `SourceAdapter`:
  - `source_id: str`, `source_label: str`, `mode: str`
  - `fetch_and_normalize(refresh: bool, cache_dir: Path) -> FetchResult` (returns `rows`, `status` (`"cached" | "live" | "skipped_missing_key" | "fallback_cache"`), `fetched_at`, `endpoint`).
- `moh_nzhs.py`: Parses NZHS long CSV format (mapping `Indicator`, `Population` / `Disability` status, `Year`, `Percent` / `Lower CI` / `Upper CI`). Supports `--refresh` from `MOH_NZHS_CSV_URL` env var (or default NZHS CSV endpoint) with fallback to `raw_cache/moh_nzhs_sample.csv`.
- `stats_nz_sdmx.py`: Queries `https://api.data.stats.govt.nz/rest/data/...` with `Ocp-Apim-Subscription-Key: $STATS_NZ_API_KEY` and `?format=csv` when `--refresh` is passed; otherwise replays `raw_cache/stats_nz_hlfs.csv`.

### 3. Manifest & `/method` Integration
- `manifest.json` includes `generated_at`, `mode` (`"offline_cache"` or `"refresh"`), `adapters` status list, and `sources` (all 12 sources with `baseline_rows`, `upstream_rows`, `exact_matches`, `rounding_diffs`, `material_drifts`, `upstream_only`, and `status`).
- `/method` renders a clean `table.data` table of all 12 sources with their baseline row count and upstream verification status.
