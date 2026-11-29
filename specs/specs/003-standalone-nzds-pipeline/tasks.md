---
description: "Ordered task breakdown for 003-standalone-nzds-pipeline (Delta Lakehouse)"
---

# Tasks: Standalone NZDS Delta Lakehouse Pipeline & Extended Outcomes Explorer

**Input**: [spec.md](file:///<repo-root>/app/.specify/specs/003-standalone-nzds-pipeline/spec.md), [plan.md](file:///<repo-root>/app/.specify/specs/003-standalone-nzds-pipeline/plan.md)

## Phase 1: Standalone Package & Cloud-Ready Delta Lake Engine (US1)

- [x] T001 [US1] Create `dashboard/pipeline/pyproject.toml`, `dashboard/pipeline/README.md`, `nzds_pipeline/__init__.py`, and `nzds_pipeline/config.py` (`LAKEHOUSE_URI` supporting local `./lakehouse` and Azure ADLS Gen2 `abfss://` `storage_options`, plus `.env` loading).
- [x] T002 [US1] Create `nzds_pipeline/lakehouse.py` wrapping `deltalake` (`write_deltalake`, ACID `DeltaTable.merge()` upserts, `history()` version metadata, and `deltalake.QueryBuilder` ANSI `.sql` runner).

---

## Phase 2: SDMX Metadata Engine & Curated Expansion Pack Ingestion (US1 + US2)

- [x] T003 [US1] Create `nzds_pipeline/connectors/sdmx_metadata.py` to fetch/cache `/rest/datastructure/STATSNZ/<FLOW_ID>?references=children` XMLs, extract dimension positions + codelists, and generate positional SDMX filter keys for National + 16 Regional Councils + Health Regions (`< 2 MB` per table).
- [x] T004 [US2] Create `nzds_pipeline/catalog.py` and `nzds_pipeline/connectors/{whaikaha_csv.py,moh_nzhs.py,stats_nz_sdmx.py}` for the curated Expansion Pack (`INC_INC_012`, `INC_INC_016`, `CEN23_HAD_058`, `CEN23_HAD_026`, `CEN23_HAD_033`, `CEN23_HAD_050`, `CEN23_HOU_102`, `CEN23_HAD_043`, `CEN23_MAO_032`, `CEN23_HAD_034`); run live `--refresh` to populate `dashboard/pipeline/raw_cache/` and `bronze/` Delta tables.

---

## Phase 3: Medallion `.sql` Transformations, Exports & CLI (US1 + US2)

- [x] T005 [US2] Create `.sql` files in `nzds_pipeline/sql/` (`silver_hlfs_income.sql`, `silver_census_rates.sql`, `gold_outcomes_mart.sql`, `gold_reconciliation.sql`) decoding SDMX codes via `bronze/meta_codelists`, pairing Census numerators with `"Total stated"` denominators (enforcing Stats NZ RR3 small-denominator `< 20` suppression), preserving `'c'` cells as `suppression = 'S'`, and auditing overlapping baseline cells.
- [x] T006 [US1] [US2] Create `nzds_pipeline/exporter.py` and `nzds_pipeline/__main__.py` (`sync`, `transform`, `reconcile`, `export`, `history`, `run`), emitting `exports/nzds_canonical_mart.csv` and `dashboard/app/src/data/{indicators,rows,manifest}.json`; update `dashboard/app/scripts/etl.py` to delegate to `dashboard/pipeline` and remove the superseded `dashboard/app/pipeline/` folder.

---

## Phase 4: Next.js Outcomes Explorer Geography Filter & Provenance Badges (US3)

- [x] T007 [US3] Update `dashboard/app/src/lib/data.ts` to support `geographies`, `tier` (`"baseline" | "extended"`), `dims.geos` (`Row[13]`), `?geo=` URL sync, and `Geography` + `Provenance` in CSV exports.
- [x] T008 [US3] Update `MeasureDashboard.tsx` (conditional Geography `<select>` defaulting to `New Zealand` + provenance badge), `MeasureSearch.tsx`, `src/app/page.tsx`, `src/app/area/[slug]/page.tsx`, and `src/app/method/page.tsx` (Delta Lakehouse Medallion provenance, table versions, and reconciliation summary).

---

## Phase 5: Automated Tests & End-to-End Verification (US1 + US2 + US3)

- [x] T009 [P] Create `dashboard/pipeline/tests/test_lakehouse.py` (`unittest` covering SDMX DSD XML decoding, geo key construction, `QueryBuilder` SQL rate/suppression math, and Azure `storage_options`) and update `dashboard/app/src/lib/data.test.ts`, `dashboard/app/scripts/test_etl.py`, and `package.json`.
- [x] T010 Run end-to-end verification: `python -m nzds_pipeline run`, `python -m nzds_pipeline history gold/outcomes_mart`, `npm run typecheck`, `npm test`, and `npm run test:etl`.
