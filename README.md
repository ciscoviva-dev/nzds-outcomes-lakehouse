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
