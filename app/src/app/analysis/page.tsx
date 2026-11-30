import type { Metadata } from "next";
import Link from "next/link";

export const metadata: Metadata = {
  title: "Analysis, Reports & Validation — NZ Disability Strategy Outcomes Explorer",
  description:
    "Technical validation reports, executed Bayesian and strategy deep-dive notebooks, A4 PDFs, and the 793-formula Excel verification workbook.",
};

const BASE = process.env.NEXT_PUBLIC_BASE_PATH ?? "";

const REPORTS = [
  {
    code: "Report 00",
    title: "Biggest Issues — Executive Validation Guide",
    summary:
      "Maps all seven headline substantive and measurement issues directly to the notebook cell (In[n]), worked mathematical proof, chart, and evidence-strength caveats.",
    pdf: `${BASE}/reports/pdf/00_biggest_issues_validation_guide.pdf`,
    html: `${BASE}/reports/html/00_biggest_issues_validation_guide.html`,
    highlights: ["7 core issues mapped", "Direct stdout cell index", "Evidence vs interpretation split"],
  },
  {
    code: "Report 01",
    title: "Exploratory Data Analysis, Suppression Audit & Simpson's Paradox",
    summary:
      "Audits the 13,084 suppressed cells in Delta v2 (109/109 baseline suppressions in the Disabled cohort), ranks 43 national percentage disparities, and proves the 17.9× crime-victimisation masking effect.",
    pdf: `${BASE}/reports/pdf/01_eda_technical_report.pdf`,
    html: `${BASE}/reports/html/01_eda_technical_report.html`,
    highlights: ["Kitagawa age decomposition", "30.0% Pacific Census suppression", "−45.9 pp (15+) / −40.3 pp (15–64) employment gap"],
  },
  {
    code: "Report 02",
    title: "Bayesian Hierarchical Shrinkage, DiD Posteriors & RR3 Uncertainty",
    summary:
      "Derives Empirical-Bayes Beta-Binomial regional partial pooling, 2018→2023 damp-housing Difference-in-Disparities posteriors (+1.86 pp, P = 1.0000), RR3 rounding convolution, and Student-t8 wage trends.",
    pdf: `${BASE}/reports/pdf/02_bayesian_modelling_technical_report.pdf`,
    html: `${BASE}/reports/html/02_bayesian_modelling_technical_report.html`,
    highlights: ["Nelson −11.5 pp shrinkage", "10 of 16 regions widened (P ≥ 0.95)", "Exact RR3 & Student-t8 derivations"],
  },
  {
    code: "Report 03",
    title: "NZDS (2026–2030) Deep-Dives: Wai 2575, Housing, PPNHI & 2051 Demand",
    summary:
      "Evaluates Rothman additive interaction contrasts on homelessness (10.0% Pacific disabled, 6.6% tāngata whaikaha Māori), tenure shifts, 20-quarter HQSC baselines, and 2024–2053 stochastic ageing demand.",
    pdf: `${BASE}/reports/pdf/03_strategy_deep_dives_technical_report.pdf`,
    html: `${BASE}/reports/html/03_strategy_deep_dives_technical_report.html`,
    highlights: ["Prime-age 30–64 employment reversal", "Kāinga Ora −2.6 pp → private +3.6 pp", "85+ disabled cohort +173.9% by 2051"],
  },
];

const NOTEBOOKS = [
  {
    code: "Notebook 01",
    title: "01_nzds_exploratory_data_analysis.ipynb",
    subtitle: "Schema audit, confidentiality suppression equity, baseline dumbbell rankings, Simpson's paradox & 16-region heatmap",
    html: `${BASE}/reports/notebooks/01_nzds_exploratory_data_analysis.html`,
    pdf: `${BASE}/reports/pdf/01_nzds_exploratory_data_analysis.pdf`,
    stats: "25 cells · 9 code cells · 4 inline figures",
  },
  {
    code: "Notebook 02",
    title: "02_bayesian_disparity_modelling.ipynb",
    subtitle: "Empirical-Bayes Beta-Binomial shrinkage, 2018→2023 damp-housing DiD forest plot, RR3 kernel & Student-t8 wage trend",
    html: `${BASE}/reports/notebooks/02_bayesian_disparity_modelling.html`,
    pdf: `${BASE}/reports/pdf/02_bayesian_disparity_modelling.pdf`,
    stats: "20 cells · 7 code cells · 3 inline figures",
  },
  {
    code: "Notebook 03",
    title: "03_strategy_deep_dives.ipynb",
    subtitle: "Wai 2575 & 'Atoatoali'o interaction contrasts, landlord-sector attribution, 20-quarter HQSC series & P05/P50/P95 projections",
    html: `${BASE}/reports/notebooks/03_strategy_deep_dives.html`,
    pdf: `${BASE}/reports/pdf/03_strategy_deep_dives.pdf`,
    stats: "20 cells · 7 code cells · 3 inline figures",
  },
];

export default function AnalysisPage() {
  return (
    <main className="max-w-6xl mx-auto w-full px-6">
      <nav className="pt-8 flex items-center gap-2 text-sm" aria-label="Breadcrumb">
        <Link href="/" className="text-brand hover:underline underline-offset-2">
          Home
        </Link>
        <span aria-hidden="true" className="text-muted">
          /
        </span>
        <span className="text-muted">Analysis &amp; reports</span>
      </nav>

      <header className="pt-6 pb-10 border-b border-rule">
        <p className="text-[12px] uppercase tracking-[0.18em] text-muted mb-3">
          Reproducible Research, Bayesian Inference &amp; Spreadsheet Audit
        </p>
        <h1 className="text-3xl md:text-5xl max-w-4xl leading-[1.12]">
          Technical reports, rendered notebooks &amp;{" "}
          <span className="text-brand">live validation pack</span>
        </h1>
        <p className="mt-5 text-base md:text-lg text-foreground max-w-3xl leading-relaxed">
          Every statistical claim is backed by executed Python notebooks reading directly from the
          standalone Delta Lakehouse, companion reports with step-by-step hand calculations and
          plain-English stakeholder explainers, and a 793-formula Excel workbook.
        </p>
      </header>

      <section className="py-10 border-b border-rule" aria-labelledby="excel-heading">
        <div className="grid md:grid-cols-2 gap-5">
          <div className="rounded-2xl border-2 border-brand bg-[#f6f3fb] p-6 flex flex-col justify-between gap-5">
            <div>
              <p className="text-[11px] uppercase tracking-[0.18em] text-brand font-medium mb-2">
                Spreadsheet Audit · 7 Worksheets · 793 Live Formulas
              </p>
              <h2 id="excel-heading" className="text-xl text-brand mb-2">
                Live Excel Calculations &amp; Cross-Reference Workbook
              </h2>
              <p className="text-[13.5px] text-foreground leading-relaxed">
                Recreates every calculation across all three notebooks using native Excel functions
                (<code>BETAINV</code>, <code>NORMDIST</code>, <code>TINV</code>,{" "}
                <code>TDIST</code>, <code>PEARSON</code>, <code>SUMPRODUCT</code>, and 5-year
                cohort projections), reconciling 31 headline metrics on{" "}
                <code>00_Index_CrossRef</code>.
              </p>
            </div>
            <div>
              <a
                href={`${BASE}/reports/nzds_calculations_validation.xlsx`}
                download
                className="inline-block rounded-full bg-brand text-white px-5 py-2.5 text-xs font-medium hover:bg-brand-dark transition-colors"
              >
                Download Excel (.xlsx)
              </a>
            </div>
          </div>

          <div className="rounded-2xl border border-rule bg-surface p-6 flex flex-col justify-between gap-5">
            <div>
              <p className="text-[11px] uppercase tracking-[0.18em] text-muted font-medium mb-2">
                Architecture &amp; ADRs · v2.0
              </p>
              <h2 className="text-xl text-brand mb-2">
                System Architecture &amp; Statistical Design Document
              </h2>
              <p className="text-[13.5px] text-foreground leading-relaxed">
                Covers end-to-end Medallion Delta schemas, SDMX positional filtering, RR3
                small-cell contracts, Bayesian ADRs, automated CI/PDF verification gates, and the
                Phase 2 Azure ADLS Gen2 &amp; Stats NZ IDI adoption blueprint.
              </p>
            </div>
            <div className="flex flex-wrap gap-3">
              <a
                href={`${BASE}/reports/pdf/SYSTEM_DESIGN_DOCUMENT.pdf`}
                target="_blank"
                rel="noopener noreferrer"
                className="rounded-full bg-brand text-white px-5 py-2.5 text-xs font-medium hover:bg-brand-dark transition-colors"
              >
                Open Design Doc (PDF)
              </a>
              <a
                href={`${BASE}/reports/html/SYSTEM_DESIGN_DOCUMENT.html`}
                target="_blank"
                rel="noopener noreferrer"
                className="rounded-full border border-rule bg-background px-5 py-2.5 text-xs font-medium text-brand hover:bg-[#f3effa] transition-colors"
              >
                Read Web HTML
              </a>
            </div>
          </div>
        </div>
      </section>

      <section className="py-12 border-b border-rule" aria-labelledby="reports-heading">
        <h2 id="reports-heading" className="text-2xl mb-2">
          Technical validation &amp; stakeholder reports
        </h2>
        <p className="text-sm text-muted mb-6 max-w-3xl">
          Each report pairs formal mathematical specifications and worked hand-calculable checks with
          plain-English explainers and policy implications.
        </p>
        <div className="grid md:grid-cols-2 gap-5">
          {REPORTS.map((r) => (
            <article
              key={r.code}
              className="rounded-2xl border border-rule bg-surface p-6 flex flex-col justify-between"
            >
              <div>
                <p className="text-[11px] uppercase tracking-[0.16em] text-muted mb-1">{r.code}</p>
                <h3 className="font-serif text-xl text-brand mb-2">{r.title}</h3>
                <p className="text-[13.5px] text-foreground leading-relaxed mb-4">{r.summary}</p>
                <ul className="flex flex-wrap gap-2 mb-5">
                  {r.highlights.map((h) => (
                    <li
                      key={h}
                      className="rounded-full border border-[#d8d3c3] bg-[#f8f6ec] px-2.5 py-0.5 text-[11.5px] text-foreground"
                    >
                      {h}
                    </li>
                  ))}
                </ul>
              </div>
              <div className="flex flex-wrap gap-3 pt-3 border-t border-rule">
                <a
                  href={r.pdf}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="rounded-full bg-brand text-white px-4 py-1.5 text-xs font-medium hover:bg-brand-dark transition-colors"
                >
                  Open A4 PDF
                </a>
                <a
                  href={r.html}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="rounded-full border border-rule bg-background px-4 py-1.5 text-xs font-medium text-brand hover:bg-[#f3effa] transition-colors"
                >
                  Read Web HTML
                </a>
              </div>
            </article>
          ))}
        </div>
      </section>

      <section className="py-12 border-b border-rule" aria-labelledby="notebooks-heading">
        <h2 id="notebooks-heading" className="text-2xl mb-2">
          Executed Jupyter notebooks
        </h2>
        <p className="text-sm text-muted mb-6 max-w-3xl">
          Generated deterministically (<code>seed = 2026</code>) against{" "}
          <code>gold/outcomes_mart</code> (<code>v2</code>) and{" "}
          <code>gold/disability_demand_projections</code> (<code>v0</code>) and verified with zero
          failed cells before rendering.
        </p>
        <div className="space-y-4">
          {NOTEBOOKS.map((nb) => (
            <article
              key={nb.code}
              className="rounded-2xl border border-rule bg-surface p-5 flex flex-col md:flex-row md:items-center justify-between gap-4"
            >
              <div className="max-w-2xl">
                <p className="text-[11px] uppercase tracking-[0.16em] text-muted">
                  {nb.code} · {nb.stats}
                </p>
                <h3 className="font-serif text-lg text-brand mt-0.5">{nb.title}</h3>
                <p className="text-[13.5px] text-foreground mt-1 leading-relaxed">{nb.subtitle}</p>
              </div>
              <div className="flex flex-wrap gap-3 shrink-0">
                <a
                  href={nb.html}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="rounded-full bg-brand text-white px-4 py-2 text-xs font-medium hover:bg-brand-dark transition-colors"
                >
                  View Rendered Notebook
                </a>
                <a
                  href={nb.pdf}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="rounded-full border border-rule bg-background px-4 py-2 text-xs font-medium text-brand hover:bg-[#f3effa] transition-colors"
                >
                  Landscape PDF
                </a>
              </div>
            </article>
          ))}
        </div>
      </section>

      <section className="py-12" aria-labelledby="automation-heading">
        <div className="rounded-xl border border-rule bg-[#f8f6ec] p-6">
          <h2 id="automation-heading" className="font-serif text-brand text-xl mb-2">
            Automated refresh lifecycle
          </h2>
          <p className="text-[13.5px] leading-relaxed max-w-3xl">
            Whenever new Stats NZ SDMX or survey releases are ingested into the{" "}
            <code>bronze → silver → gold</code> Delta Lakehouse tables, running{" "}
            <code>python notebooks/build/run_all.py</code> re-executes all three notebooks, extracts
            updated chart PNGs, rebuilds the 793-formula Excel workbook, asserts all 31 reconciliation
            checks via <code>verify_all.py</code>, and regenerates every HTML and PDF artifact above.
          </p>
        </div>
      </section>
    </main>
  );
}
