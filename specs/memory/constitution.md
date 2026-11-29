# Project Constitution: NZ Disability Strategy — Outcomes Explorer

## Version: 1.0.0

## Principles
1. **WCAG 2.2 Level AA by Construction**: Every interactive control, chart, and table must be keyboard-operable, screen-reader accessible, and meet contrast (4.5:1 text, 3.0:1 non-text) and non-colour-only encoding requirements. Automated accessibility checks (`npm run lint:a11y`) must pass with zero failures.
2. **Statistical Fidelity (No Fabrication)**: Never interpolate missing filter combinations, never zero-fill suppressed cells, and never compute synthetic significance tests from rounded confidence bounds. Only re-display published cells and published 95% confidence intervals.
3. **Static, Self-Contained Delivery**: All data, fonts, and filtering run client-side from pre-built static assets with no external runtime dependencies or backend APIs. Static prerendering (`generateStaticParams`) must remain intact.
4. **Citable, Reproducible Outputs**: Every measure and demographic slice must be addressable by URL, inspectable as an accessible HTML table, and exportable/printable cleanly.
5. **Strict Type & Data Integrity**: TypeScript (`tsc --noEmit`), Next.js production builds (without `ignoreBuildErrors`), and automated ETL/data-slice tests must pass after any change.
