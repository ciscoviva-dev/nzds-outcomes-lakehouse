# Feature Specification: Production Hardening — NZDS Outcomes Explorer

**Feature Branch**: `001-production-hardening`  
**Created**: 2026-11-19  
**Status**: Draft  
**Input**: Agreed improvements from project review and `/grill-me` alignment session.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Accurate Data, Suppression Reporting & Unit-Aware Comparisons (Priority: P1)

As a policy analyst or reader, I want the dashboard and `/method` page to report accurate suppression counts, list excluded single-arm measures, display unit-appropriate headline phrasing, and include a Gap column in the data table so that every published number and methodological statement is trustworthy.

**Why this priority**: Factual inaccuracies (such as reporting `0` suppressed cells when `109` exist, or reading `"$1,200 of disabled people"`) undermine credibility in a government/public-facing dataset.

**Independent Test**: Run ETL and inspect `indicators.json`, `/method`, and measure pages for `Percentage`, `Median dollars`, and `Average (mean)` indicators; verify suppressed count is `109`, the 5 excluded measures are listed, default filters always yield non-empty data, and the table displays a `Gap` column.

**Acceptance Scenarios**:

1. **Given** the source CSV has 109 rows with `Suppression == "S"`, **When** the ETL script runs, **Then** `indicators.json` records the true per-indicator and total (`109`) suppressed counts, and `/method` displays `109`.
2. **Given** 5 indicators in the source CSV publish only `Disability_status == "All"`, **When** the ETL script runs, **Then** those 5 measures remain excluded from the interactive dashboard, their names and exclusion reason are emitted in `indicators.json`, and `/method` lists all 5 explicitly.
3. **Given** a measure with unit `Median dollars` or `Average (mean)`, **When** a user views the measure page, **Then** the headline summary uses grammatically natural phrasing (e.g., `"for disabled people compared with ... for non-disabled people"`) rather than `"of disabled people"`.
4. **Given** any measure with both arms visible, **When** a user switches to **Show data table**, **Then** the table includes a `Gap` column (`Disabled − Non-disabled`) formatted via `formatGap`, while keeping 95% confidence intervals per-arm only.
5. **Given** any of the 45 dashboard measures, **When** `defaultFilter` resolves on initial load, **Then** the resulting slice is guaranteed to contain at least one published observation.

---

### User Story 2 - Accessible Chart Value Inspection & Line-Chart Completeness (Priority: P1)

As a keyboard, screen-reader, or sighted user viewing a chart, I want to inspect exact values on hover or keyboard focus for any period count, and see accurate 95% confidence intervals and honest gap breaks on line charts (`> 8` periods).

**Why this priority**: Currently, charts with 7–8 bars or `> 8` periods hide exact values unless the user switches to table view, and line charts omit 95% CI indicators and bridge across missing/suppressed dates.

**Independent Test**: Open a >8-period measure (e.g., quarterly HLFS) and a <=6-period measure; verify hover and Tab-focus reveal exact values and 95% CIs, line paths break across missing dates, and 95% CIs are rendered in line mode.

**Acceptance Scenarios**:

1. **Given** a bar or line chart of any length, **When** a user hovers over or focuses a data point/bar with the keyboard, **Then** an accessible tooltip/readout displays the period, series name, value, and 95% CI (when available).
2. **Given** a series with `> 8` periods (line mode) that has a missing or suppressed date in the middle, **When** the chart renders, **Then** the line breaks across the gap rather than connecting non-adjacent periods.
3. **Given** a series with `> 8` periods (line mode) and published 95% CI bounds, **When** the chart renders, **Then** 95% confidence intervals are visually represented (e.g., subtle CI band or whiskers) consistent with the chart footer.

---

### User Story 3 - Deep-Linkable Demographic Slices & Measure Search (Priority: P2)

As an analyst sharing a specific finding (e.g., Māori or Pacific peoples, or a specific age band), I want filter selections and chart/table mode synced to the URL, and a search bar on the home page to jump directly to any of the 45 measures.

**Why this priority**: Fulfils the core promise that every number and slice is a linkable URL, and reduces navigation friction across 45 measures while preserving the 7 source `Outcome_area` buckets.

**Independent Test**: Change filters and toggle table view on `/measure/[id]`, copy the URL, and open it in a new tab—verify the exact slice and view restore. On `/`, type a keyword (e.g., `"distress"` or `"HLFS"`) and verify matching measures appear and link directly to `/measure/[id]`.

**Acceptance Scenarios**:

1. **Given** a user changes a filter or switches to **Show data table** on `/measure/[id]`, **When** the state updates, **Then** non-default filter values and `view=table` are reflected in the URL query string via `history.replaceState` without breaking static prerendering.
2. **Given** a URL with query parameters (e.g., `?eth=M%C4%81ori&view=table`), **When** the page loads, **Then** the dashboard initializes with those validated filter values (falling back gracefully to defaults if a parameter is invalid for that measure).
3. **Given** a user is on `/`, **When** they type into the measure search input, **Then** matching measures across the 7 outcome areas are filtered live by name or source and link directly to `/measure/[id]`.

---

### User Story 4 - Print Stylesheet & CSV Export (Priority: P2)

As a user preparing a briefing or further analysis, I want to print a clean report view of a measure and download the active filtered slice as a CSV file.

**Why this priority**: Enables offline/briefing use of the dashboard without screenshot workarounds.

**Independent Test**: Click **Download CSV** on `/measure/[id]` and verify the downloaded file contains the active slice's dates, disabled/non-disabled values, 95% CI bounds, and gap. Trigger Print Preview (`@media print`) and verify nav/filter-rail chrome is hidden and active filter summary, chart, and data table render cleanly.

**Acceptance Scenarios**:

1. **Given** a user is viewing a populated slice on `/measure/[id]`, **When** they click **Download CSV**, **Then** a `.csv` file downloads containing `Date`, `Disabled`, `Disabled 95% CI Low`, `Disabled 95% CI High`, `Non-disabled`, `Non-disabled 95% CI Low`, `Non-disabled 95% CI High`, and `Gap`, with metadata/filter context.
2. **Given** a user prints `/measure/[id]`, **When** `@media print` applies, **Then** site navigation, footer links, and interactive filter controls are hidden, while the measure heading, active filter summary, chart, and data table are all printed cleanly.

---

### User Story 5 - Build & Test Hardening (Priority: P3)

As a maintainer, I want strict TypeScript enforcement during builds and an automated unit/data-integrity test suite covering ETL and client-side data logic so regressions are caught immediately.

**Why this priority**: Ensures the production-hardened behaviour stays verified without adding heavy test framework dependencies.

**Independent Test**: Run `npm run typecheck`, `npm test`, `python -m unittest`, `npm run build`, and `npm run lint:a11y`—all exit 0.

**Acceptance Scenarios**:

1. **Given** `next.config.ts` no longer sets `typescript: { ignoreBuildErrors: true }`, **When** `npm run build` runs, **Then** TypeScript validation runs and passes.
2. **Given** the zero-bloat test suite (`node --test` for `data.ts` + Python `unittest` for `etl.py`), **When** tests run, **Then** they verify all 45 indicators resolve non-empty default slices, `formatValue`/`formatGap`/`slice` behave correctly, and ETL produces 109 suppressed cells and 5 excluded measures.

---

### Edge Cases

- What happens when a measure has only one arm (`Disabled` or `Non-disabled`) for a specific filter slice or when the user unchecks one disability status checkbox? The `Gap` column renders `"–"`, the headline summary omits the broken comparison phrasing, and CSV export leaves the unchecked/missing arm blank.
- What happens when URL query parameters contain an option that does not exist for that indicator (e.g., `?age=0-14%20years` on an adult-only measure)? Invalid query parameters are ignored and fall back to `defaultFilter`.
- What happens when a user clicks **Reset** on the filter rail? Filters and URL query parameters reset cleanly to the default slice.
- What happens on `Download CSV` when `hasData` is false? The export button is disabled or hidden when there is no data to export.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: `scripts/etl.py` MUST count `Suppression == "S"` rows prior to filtering out non-numeric `Indicator_value` rows and emit both per-indicator suppressed counts and an `excluded` list of the 5 single-arm indicators in `src/data/indicators.json`.
- **FR-002**: `src/app/method/page.tsx` MUST display the accurate suppressed cell count (`109`) and render the list of 5 excluded single-arm measures from `indicators.json`.
- **FR-003**: `defaultFilter(indicatorIndex)` in `src/lib/data.ts` MUST guarantee a non-empty initial slice by verifying the combined filter tuple matches at least one row in `rows.json`.
- **FR-004**: `MeasureDashboard.tsx` MUST adapt headline summary prose for non-percentage units (`Median dollars`, `Average (mean)`), add a `Gap` column to the data table, and provide a **Download CSV** action for the active slice.
- **FR-005**: `Chart.tsx` MUST provide hover and keyboard-focus tooltips for data points/bars, break line paths across missing/suppressed dates when `dates.length > 8`, and render 95% confidence intervals in line mode.
- **FR-006**: `MeasureDashboard.tsx` MUST sync non-default filter selections and `view=table` state with URL query parameters via `history.replaceState` and read them on mount, preserving static prerendering.
- **FR-007**: `src/app/page.tsx` MUST provide a client-side search/filter input to find and navigate directly to any of the 45 measures while keeping the 7 source `Outcome_area` cards.
- **FR-008**: `src/app/globals.css` MUST include `@media print` rules that hide interactive chrome and format the measure header, active filter summary, chart, and table for print.
- **FR-009**: `next.config.ts` MUST remove `typescript: { ignoreBuildErrors: true }`, and `package.json` MUST expose test scripts using `node --test` and Python `unittest`.

### Key Entities

- **Indicator (`indicators.json`)**: Measure metadata (`id`, `name`, `area`, `measureType`, `unit`, `sources`, `periods`, `rows`, `suppressed`, and available filter dimensions).
- **ExcludedIndicator (`indicators.json`)**: Single-arm indicator excluded from the comparison dashboard (`name`, `area`, `measureType`, `statuses`).
- **Observation Row (`rows.json`)**: Index-encoded tuple `[indicator, date, age, eth, gender, status, value, low, high, std, cat, period, source]`.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: `indicators.json` reports `suppressed` total = `109` and `excluded` length = `5`, matching the source CSV.
- **SC-002**: 100% of the 45 dashboard indicators resolve a non-empty `defaultFilter` slice in automated tests.
- **SC-003**: `npm run typecheck`, `npm test`, `python -m unittest`, and `npm run lint:a11y` all pass with 0 failures and 0 contrast/structure regressions.
- **SC-004**: Every measure page supports URL-synced demographic slicing, keyboard-accessible chart value inspection, CSV download, and clean print output.
