---
description: "Ordered task breakdown for 002-hybrid-data-pipeline"
---

# Tasks: Hybrid Multi-Source Data Pipeline (Python + SQL)

**Input**: [spec.md](file:///<repo-root>/app/.specify/specs/002-hybrid-data-pipeline/spec.md), [plan.md](file:///<repo-root>/app/.specify/specs/002-hybrid-data-pipeline/plan.md)

## Phase 1: SQL Schema & Source Contracts (US1 + US2)

- [x] T001 [US1] Create `pipeline/schema.sql` defining `stg_observations`, `stg_upstream`, `excluded_indicators`, and `reconciliation_results` in SQLite.
- [x] T002 [P] [US2] Create `pipeline/sources/base.py` defining `UpstreamRow`, `FetchResult`, and `SourceAdapter` protocol, plus `pipeline/__init__.py` and `pipeline/sources/__init__.py`.
- [x] T003 [P] [US1] Create `pipeline/sources/whaikaha_csv.py` to ingest and validate the Whaikaha baseline CSV into `stg_observations`.

---

## Phase 2: Upstream Connectors & Raw Cache (US2)

- [x] T004 [P] [US2] Create `pipeline/raw_cache/moh_nzhs_sample.csv` and `pipeline/sources/moh_nzhs.py` (Ministry of Health NZHS CSV adapter with `--refresh` + offline cache fallback).
- [x] T005 [P] [US2] Create `pipeline/raw_cache/stats_nz_hlfs.csv` and `pipeline/sources/stats_nz_sdmx.py` (Stats NZ ADE SDMX REST API adapter using `STATS_NZ_API_KEY` / `Ocp-Apim-Subscription-Key` on `--refresh` + offline cache fallback).

---

## Phase 3: SQL Reconciliation, Pipeline Runner & ETL Integration (US1 + US3)

- [x] T006 [US3] Create `pipeline/reconcile.sql` to join `stg_observations` and `stg_upstream` in SQLite and classify `exact`, `rounding`, `drift`, and `upstream_only` rows.
- [x] T007 [US1] [US3] Create `pipeline/run.py` (--refresh CLI, SQLite execution, JSON exports for `indicators.json`, `rows.json`, and `manifest.json`) and update `scripts/etl.py` to delegate to `pipeline.run` while keeping `slug` and `date_key` exports intact.
- [x] T008 [US1] [US2] [US3] Run `npm run data` and verify `pipeline/staging.db`, `src/data/indicators.json`, `src/data/rows.json`, and `src/data/manifest.json`.

---

## Phase 4: `/method` Provenance Table & Tests (US3)

- [x] T009 [US3] Update `src/lib/data.ts` to export `manifest` from `src/data/manifest.json` and update `src/app/method/page.tsx` to render the **Source provenance & reconciliation** table.
- [x] T010 [P] [US1] [US2] [US3] Create `pipeline/test_pipeline.py` (`unittest`) testing SQLite schema, both upstream adapters (offline cache + mocked `--refresh` + missing API key fallback), and SQL reconciliation drift classification; update `package.json` `test:etl` to run both `scripts/test_etl.py` and `pipeline/test_pipeline.py`.
- [x] T011 Run full verification: `npm run data`, `npm run typecheck`, `npm test`, and `npm run test:etl`.
