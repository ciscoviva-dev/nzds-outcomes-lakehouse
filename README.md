# NZ Disability Strategy — Outcomes Explorer

A static, accessible explorer for the **NZ Disability Strategy 2026–2030 outcomes monitoring
dataset**. It compares disabled and non-disabled people on 45 indicators where the source publishes
both figures, using strictly matched cohorts.

Prototype for interview discussion — not an official publication.

---

## What it does

| Route | Content |
|---|---|
| `/` | Catalogue of 45 comparable indicators: dual bars, explicit gap, filters by area, search, sort; toggle to a semantic data table |
| `/indicator/[id]` | One indicator: headline comparison, trend (where the source has ≥2 periods), and how the gap varies by age, gender and ethnicity |
| `/method` | How the headline pair is chosen, age-standardisation, suppression, limitations, and the indicators excluded |

### The three things it does deliberately

1. **Matched cohorts, always.** Disabled and non-disabled figures come from the same source, period,
   age band, standardisation and category. The build script enforces this; it cannot drift.
2. **No fake global toggle.** Only 5 of 50 indicators publish an age-standardised series. Instead of
   offering a site-wide "standardised" switch that would be wrong for 90% of the data, each
   indicator is labelled `age-standardised` or `unstandardised`.
3. **The gap is shown, not implied.** Each row states disabled, non-disabled and the difference. The
   method page explains that a positive gap is an advantage for employment and a disadvantage for
   unmet need — the sign alone does not tell you which.

### Accessibility

- Full keyboard navigation; visible 3px focus rings; skip link
- Every chart has a "view as table" alternative with real `<table>`, `<caption>` and `<th scope>`
- `aria-live` result count when filters change; `aria-pressed` on all toggles
- Semantic headings, no colour-only encoding, text at 100% zoom reflows

---

## Data pipeline

```
../NZDS-2026-2030-outcomes-monitoring-dashboard-data.csv   (8,930 rows × 17 columns)
        │
        ▼  python scripts/etl.py
src/data/indicators.json                                    (43 KB, committed)
        │
        ▼  Next.js static build
   45 indicator pages + method
```

The ETL chooses, per indicator:

1. **Age band** — `15-64 years`, then `15 years and over`, then whichever single band has both arms
2. **Standardisation** — `Age-standardised` where published, otherwise `Non-standardised`
3. **Category** — the overall category (e.g. "any offence") where one exists
4. **Period** — latest available

…then emits the headline pair, a time series, cuts by age/gender/ethnicity, and a suppression count.

```bash
npm run data      # rebuild src/data/indicators.json
npm run dev       # http://localhost:3000
npm run typecheck
npm run build
npm run lint:links     # with a server running
npm run lint:spacing
```

---

## What it deliberately does not do

- **No region filter.** The dataset has no region column, despite the analysis document implying one.
- **No "34 Actions" linkage.** There is no actions data in the dataset.
- **No NZSL video or Easy Read toggles.** Those are content projects, not UI switches — and claiming
  them without the content would be worse than omitting them.
- **No confidence intervals in the comparison list.** The source has 95% bounds on 8,619 rows; adding
  them to the catalogue view is the obvious next step.

## Next steps, in order

1. Show 95% confidence bounds on the indicator page (data is already in the CSV).
2. Add a "difference is within the margin of error" flag, as the Stats NZ report does.
3. Group the catalogue by strategy outcome area rather than source `Outcome_area`.
4. A one-command refresh documented for analysts so Power BI habits can be retired.
