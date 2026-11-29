---
description: "Ordered task breakdown for 001-production-hardening"
---

# Tasks: Production Hardening — NZDS Outcomes Explorer

**Input**: [spec.md](file:///<repo-root>/app/.specify/specs/001-production-hardening/spec.md), [plan.md](file:///<repo-root>/app/.specify/specs/001-production-hardening/plan.md)

## Phase 1: Foundational & ETL (US1 + US5)

- [x] T001 [US1] Fix suppression counting (`Suppression == "S"` before `val.notna()` filter) and emit `excluded` single-arm measures in `scripts/etl.py`; re-run `npm run data` to regenerate `src/data/indicators.json` and `src/data/rows.json`.
- [x] T002 [P] [US5] Add `scripts/test_etl.py` (`unittest`) verifying `indicators.json` has 45 active indicators, 109 total suppressed cells, 5 excluded measures, and deterministic slugs.
- [x] T003 [US1] Update `src/lib/data.ts`: export `excludedIndicators`, make `defaultFilter` verify the combined slice is non-empty (falling back to the most frequent actual row tuple), and add pure helpers (`formatHeadlineComparison`, `buildCsv`, `filterToSearchParams`, `searchParamsToFilter`).
- [x] T004 [P] [US5] Add `src/lib/data.test.ts` (`node --experimental-strip-types --test`) verifying all 45 indicators resolve non-empty `defaultFilter` slices, `formatValue`/`formatGap`, `buildCsv`, and URL param round-trips.

---

## Phase 2: User Story 1 & 3 & 4 — Method Page, MeasureDashboard & Home Search

- [x] T005 [US1] Update `src/app/method/page.tsx` to display the accurate `suppressed` count (`109`) and list all 5 `excludedIndicators` with their outcome area and measure type.
- [x] T006 [US1] [US3] [US4] Update `src/components/MeasureDashboard.tsx`:
  - Use unit-aware headline phrasing and handle single-arm/missing latest dates cleanly.
  - Use `indicator.rows` instead of re-filtering `allRows`.
  - Add a `Gap` (`Disabled − Non-disabled`) column to the data table.
  - Sync non-default filters and `view=table` to URL query params via `history.replaceState` + mount read.
  - Add a **Download CSV** button exporting the active filtered slice.
  - Add `.no-print` / `print:block` structure so print includes active filter summary, chart, and table.
- [x] T007 [P] [US3] Create `src/components/MeasureSearch.tsx` and integrate it into `src/app/page.tsx` to search all 45 measures by name, area, or source.

---

## Phase 3: User Story 2 — Accessible Chart Upgrades (`Chart.tsx`)

- [x] T008 [US2] Update `src/components/Chart.tsx`:
  - Split `disabled` and `nonDisabled` line series into contiguous segments so lines break across missing/suppressed dates.
  - Render translucent 95% CI bands (`<polygon>`) in line mode (`dates.length > 8`) where `low != null && high != null`.
  - Add hover and keyboard-focus (`tabIndex={0}`) tooltips/readout bar on bars and line points showing period, series, value, and 95% CI.

---

## Phase 4: User Story 4 & 5 — Print CSS, Layout & Build/Audit Verification

- [x] T009 [P] [US4] Add `@media print` rules in `src/app/globals.css` (hiding header/footer/filter-rail/buttons and ensuring clean page layout).
- [x] T010 [US5] Remove `typescript: { ignoreBuildErrors: true }` from `next.config.ts` and add `"test"` and `"test:etl"` scripts to `package.json`.
- [x] T011 [US5] Run verification suite (`npm run typecheck`, `npm test`, `npm run test:etl` passed; `npm run build` compiled & passed TypeScript, hit Windows sandbox `EPERM` on `.segments` mkdir during static prerendering — run `npm run build && npm run lint:a11y` locally).
