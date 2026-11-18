# NZ Disability Strategy — Outcomes Dashboard

A static rebuild of the **NZ Disability Strategy 2026–2030 outcomes monitoring dashboard**, driven by
the same published data but rendered as accessible HTML and SVG instead of a Power BI embed.

Prototype for interview discussion — not an official publication.

---

## Routes

| Route | Content |
|---|---|
| `/` | Baseline report cover: area tiles, counts, entry point |
| `/area/[slug]` | Measures in one outcome area, split into Primary and Supporting |
| `/measure/[id]` | The dashboard: filter rail + chart + data table, one per measure |
| `/method` | Filters, confidence intervals, standardisation, suppression, sources |

## The measure page

Modelled on the published Power BI pages:

- **Filter rail** — Disability status (both arms toggleable), Age, Ethnicity, Gender,
  Standardisation, Category, Data collection period
- **Chart** — grouped bars by period with **95% confidence whiskers**, switching to a line beyond
  eight periods; hover for the underlying value
- **Table view** — the same numbers with explicit confidence bounds, for screen readers and copying
- **Source footer** — the agency and survey behind the measure

Defaults mirror the published dashboard: `15 years and over`, `All` ethnicity and gender, the
overall category, and the most common collection period. Verified against screenshot 34 of 65
(“Good health in adults”), which this build reproduces exactly: 57.9 / 90.9, 62.0 / 89.1, 57.0 /
89.1, 60.1 / 87.8.

## Why this instead of Power BI

| | Power BI embed | This |
|---|---|---|
| Screen readers | Canvas chart, no accessible data | `<table>` alternative on every chart |
| Deep links | One URL for the whole report | Every measure is a linkable URL |
| Filtering | Server round-trip | Instant, client-side (7,344 rows, 287 KB) |
| Copy a number | Not possible | Selectable text |

---

## Accessibility

Target: **WCAG 2.2 Level AA**, which the NZ Government [Web Accessibility Standard 1.2](https://www.digital.govt.nz/standards-and-guidance/nz-government-web-standards/web-accessibility-standard-1-2)
has required since 17 March 2025.

### Implemented

| Need | How |
|---|---|
| Blind / low vision | Every chart is a `<figure>` with a `<figcaption>` and an `aria-label` summarising direction and range; a full data table with explicit 95% CI bounds is one button away |
| Colour vision deficiency | Series differ in **lightness** (1.93:1 apart) as well as hue, and the legend names the position ("left bar" / "right bar") |
| Screen reader users | `lang="en-NZ"`, skip link, semantic headings, `<table>` with `caption`/`scope`, `aria-pressed` toggles, `aria-live` announcing filter results |
| Keyboard users | All controls are native `<select>` / `<input type=checkbox>` / `<button>`; visible 3px focus ring; no drag or hover-only interaction |
| Motor impairment | Pointer targets ≥ 24 px; checkbox labels are padded and clickable |
| Cognitive load | The headline comparison is stated in words above the chart — the chart is never the only route to a number |
| Photosensitivity / vestibular | No animation, no flashing, no parallax |

### Measured, not assumed

`npm run lint:a11y` reads the actual colours out of the source and checks every
foreground/background pair against WCAG, then scans the built HTML for missing
labels, unnamed SVGs, heading jumps and missing live regions.

```
contrast failures: 0
structure issues: 0
pages checked: 8
```

Two failures were found and fixed: the non-disabled series (`#7aa9b5` → `#568c9a`,
2.57:1 → 3.74:1) and table header text (`#6b7280` → `#5f6673`, 4.38:1 → 5.24:1). Table headers were the one place normal text fell below 4.5:1.

### Not done — needs people, not code

- **Testing with actual assistive technology.** I can verify markup, contrast and structure here; I
  cannot run NVDA, JAWS or VoiceOver. Until a screen reader user has driven it, this is
  *conformance by inspection*, not user-tested.
- **400% zoom / 320 px reflow and text-spacing overrides.** The layout is responsive and the chart
  is a scaling SVG, but those two WCAG checks need a visual pass.
- **Easy Read and NZSL versions.** These are content productions per measure, not a UI toggle.
  Claiming them without the content would be worse than omitting them.
- **Plain-language measure descriptions.** Names like "Percentage of adults with high or very high
  psychological distress in the past 4 weeks" are the source's wording; rewriting 45 of them is an
  editorial task.

---

## Data

```
../NZDS-2026-2030-outcomes-monitoring-dashboard-data.csv   (8,930 rows × 17 columns)
        │  python scripts/etl.py
        ├─ src/data/indicators.json   45 measures + metadata      (27 KB)
        └─ src/data/rows.json         7,344 observations          (287 KB)
                                      index-encoded for client filtering
```

Only rows that publish **both** a disabled and a non-disabled figure are included; the five measures
with no comparison arm are excluded from the dashboard and named in `/method`.

```bash
npm run data       # rebuild both JSON files
npm run dev        # http://localhost:3000
npm run typecheck
npm run build
npm run lint:links     # requires a running server
npm run lint:spacing
```

## Deliberate choices

- **No site-wide “age-standardised” switch.** Only 5 of 45 measures publish a standardised series;
  the filter appears only where one exists, and defaults to it.
- **No interpolation.** Unpublished filter combinations return an empty state, never an estimate.
- **Suppressed cells are omitted**, not zero-filled — 109 cells, all in the disabled cohort.
- **No region filter** — the dataset has no region column.
- **No NZSL / Easy Read switches** — those need content, not UI.

## Next steps

1. Add a difference-with-confidence column (currently the gap is only in the table view).
2. Group measures by strategy outcome rather than the source `Outcome_area`.
3. Add a print stylesheet for PDF export.
