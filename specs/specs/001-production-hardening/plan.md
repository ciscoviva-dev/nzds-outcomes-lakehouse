# Implementation Plan: Production Hardening — NZDS Outcomes Explorer

**Branch**: `001-production-hardening` | **Date**: 2026-11-19 | **Spec**: [spec.md](file:///<repo-root>/app/.specify/specs/001-production-hardening/spec.md)  
**Input**: Feature specification from `.specify/specs/001-production-hardening/spec.md`

## Summary

Harden the NZ Disability Strategy Outcomes Explorer for production by:
1. Fixing ETL suppression counting (`109` cells) and emitting the `5` excluded single-arm measures in `indicators.json` for display on `/method`.
2. Guaranteeing non-empty `defaultFilter` slices, unit-aware headline phrasing, a `Gap` column in the data table, and CSV export in `MeasureDashboard.tsx`.
3. Upgrading `Chart.tsx` with keyboard/hover tooltips, contiguous line segments that break on missing dates, and 95% CI rendering in line mode (`> 8` periods).
4. Syncing demographic filters and table/chart view to URL query parameters via `history.replaceState`, adding a measure search component on `/`, adding `@media print` rules, removing `ignoreBuildErrors`, and adding `node --test` + `unittest` suites.

## Technical Context

**Language/Version**: TypeScript 5 / React 19.2.4 / Next.js 16.2.4 (Node.js v22.21.1), Python 3 (pandas, unittest)  
**Primary Dependencies**: Next.js App Router, Tailwind CSS v4 (`@tailwindcss/postcss`), local `roboto` / `roboto-serif` `.woff2` fonts  
**Storage**: Static JSON (`src/data/indicators.json`, `src/data/rows.json`) generated from `../NZDS-2026-2030-outcomes-monitoring-dashboard-data.csv`  
**Testing**: `node --experimental-strip-types --test` (unit + data-integrity tests), `python -m unittest` (ETL tests), `tsc --noEmit`, `scripts/a11y_audit.py`  
**Target Platform**: Static/SSR Next.js web application (WCAG 2.2 Level AA)  
**Performance Goals**: Instant client-side filtering over 7,344 rows (< 5 ms per slice); zero external network requests at runtime  
**Constraints**: Preserve static prerendering (`generateStaticParams`); no interpolation or synthetic significance tests; zero new npm runtime dependencies  
**Scale/Scope**: 45 active measures, 5 excluded single-arm measures, 7 outcome areas, 7,344 observation rows

## Constitution Check

- [x] **WCAG 2.2 Level AA by Construction**: Chart tooltips use focusable SVG/button triggers + `aria-live`/visible readout, preserving `role="img"` + `aria-label` + table alternative; contrast pairs remain compliant (`npm run lint:a11y`).
- [x] **Statistical Fidelity**: Line charts break across missing/suppressed dates rather than interpolating; `Gap` column shows point difference only (no synthetic CI/significance test); excluded measures are documented rather than fabricated.
- [x] **Static, Self-Contained Delivery**: URL sync uses `history.replaceState` + `useEffect` mount read so `generateStaticParams` static prerendering stays intact without `<Suspense>` fallback flicker.
- [x] **Citable, Reproducible Outputs**: Every demographic slice has a shareable URL, CSV download, and clean `@media print` layout.
- [x] **Strict Type & Data Integrity**: `typescript: { ignoreBuildErrors: true }` is removed from `next.config.ts`; automated tests verify all 45 measures and ETL invariants.

## Project Structure

### Documentation (this feature)

```text
.specify/
├── memory/
│   └── constitution.md
└── specs/
    └── 001-production-hardening/
        ├── spec.md
        ├── plan.md
        └── tasks.md          # Phase 3 output
```

### Source Code (affected files)

```text
dashboard/app/
├── next.config.ts                  # Remove ignoreBuildErrors: true
├── package.json                    # Add test and test:etl scripts
├── scripts/
│   ├── etl.py                      # Count Suppression=="S" pre-filter; emit excluded[]
│   └── test_etl.py                 # Python unittest suite for ETL invariants
└── src/
    ├── app/
    │   ├── globals.css             # Add @media print rules
    │   ├── layout.tsx              # Clean main/skip-link focus target
    │   ├── method/page.tsx         # Render accurate suppressed count + 5 excluded measures
    │   └── page.tsx                # Embed client-side MeasureSearch component
    ├── components/
    │   ├── Chart.tsx               # Hover/focus tooltips, line gap-breaking, line 95% CI bands
    │   ├── MeasureDashboard.tsx    # URL query sync, unit-aware headline, Gap column, CSV export, print summary
    │   └── MeasureSearch.tsx       # Client-side search across all 45 measures on Home
    └── lib/
        ├── data.ts                 # Joint-valid defaultFilter, excludedIndicators, CSV/URL/headline helpers
        └── data.test.ts            # Node built-in test runner suite for data.ts & all 45 indicators
```

## Technical Design Details

### 1. ETL & Data Layer (`scripts/etl.py`, `src/lib/data.ts`)
* **`etl.py`**:
  * Read full CSV into `raw_df`. Identify indicators that have both `"Disabled"` and `"Non-disabled"` in `Disability_status` vs. `excluded` indicators that lack a comparison arm.
  * Count `suppressed` per indicator from `raw_df` where `Disability_status.isin(["Disabled", "Non-disabled"])` and `Suppression.str.strip() == "S"` **before** filtering `val.notna()`.
  * Emit `"excluded": [...]` alongside `"indicators": [...]` in `src/data/indicators.json`.
* **`data.ts`**:
  * Use relative JSON imports or keep `data.ts` clean so `node --experimental-strip-types --test` can import it directly (we can use relative `../data/indicators.json` and `../data/rows.json` with `with { type: "json" }` or standard imports compatible with both Next.js and Node 22).
  * Update `defaultFilter(indicatorIndex)`: after computing preferred picks, check `slice(indicatorIndex, candidate)`. If both `disabled` and `nonDisabled` are empty, select the most frequent existing `(age, eth, gender, std, cat, period)` tuple from `mine`.
  * Export pure helpers: `formatGap`, `formatValue`, `isPercent`, `buildCsv(indicator, filter, data)`, `filterToSearchParams(filter, defaults, asTable)`, `searchParamsToFilter(params, indicator, defaults)`.

### 2. Chart Upgrades (`src/components/Chart.tsx`)
* **Contiguous Line Segments**: Split `disabled` and `nonDisabled` into contiguous runs based on adjacent indices in `dates` (if `dates.indexOf(curr.date) - dates.indexOf(prev.date) > 1`, start a new `<polyline>` segment).
* **Line-Mode 95% CIs**: For each contiguous run where `low != null && high != null`, render a subtle translucent CI band (`<polygon>` with `fillOpacity={0.14}`) plus subtle vertical whisker lines on focus/hover so CIs are visible without visual clutter.
* **Accessible Hover & Keyboard-Focus Tooltips**:
  * Track `active: { series: "disabled" | "nonDisabled"; date: string } | null` in state.
  * Render focusable `<g>` / `<circle>` / `<rect>` targets (`tabIndex={0}`, `onFocus`, `onBlur`, `onMouseEnter`, `onMouseLeave`, `aria-label` with exact value and CI) and display an HTML/SVG readout bar directly below/above the chart (never clipped by SVG edges) showing Period, Series, Value, and 95% CI.

### 3. Dashboard, URL Sync, Search, Print & CSV (`MeasureDashboard.tsx`, `MeasureSearch.tsx`, `globals.css`)
* **URL Sync**: On mount (`useEffect`), parse `window.location.search` with `searchParamsToFilter` to hydrate `f` and `asTable`. On subsequent changes, call `window.history.replaceState(null, "", nextUrl)` with only non-default params (`age`, `eth`, `gender`, `std`, `cat`, `period`, `dis=0`, `nondis=0`, `view=table`).
* **Unit-Aware Headline**: When `isPercent(indicator.unit)` is true, keep `"X% of disabled people against Y% of non-disabled people"`; otherwise render `"X for disabled people compared with Y for non-disabled people"`, and handle single-arm or suppressed latest dates gracefully without broken `"– of disabled people"` phrasing.
* **Data Table Gap Column**: Add `<th scope="col" className="text-right">Gap</th>` and render `formatGap(indicator.unit, d && n ? d.value - n.value : null)`.
* **CSV Export**: Client-side `Blob` download (`${indicator.id}.csv`) with metadata header comment or columns `Date, Disabled, Disabled_CI_Low, Disabled_CI_High, Non_disabled, Non_disabled_CI_Low, Non_disabled_CI_High, Gap`.
* **Print (`@media print`)**: Hide `header`, `footer`, `.no-print` (filter rail, view toggle, action buttons), and force `.print-only` / table+chart visibility so both the chart and data table print cleanly on paper/PDF.
* **Home Search (`MeasureSearch.tsx`)**: Filter `indicators` by name, area, or source with instant keyboard-accessible links to `/measure/[id]`.

### 4. Build & Test Hardening
* Remove `typescript: { ignoreBuildErrors: true }` from `next.config.ts`.
* Add `src/lib/data.test.ts` (`node --experimental-strip-types --test src/lib/data.test.ts`) and `scripts/test_etl.py` (`python -m unittest scripts/test_etl.py`).

## Complexity Tracking

*No Constitution violations. All additions use existing stack primitives with zero new npm runtime dependencies.*
