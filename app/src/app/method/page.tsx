import Link from "next/link";
import { areas, dims, excludedIndicators, indicators, manifest, rows } from "@/lib/data";

export const metadata = { title: "Method & data · Outcomes Explorer" };

export default function MethodPage() {
  const baselineIndicators = indicators.filter((i) => i.tier !== "extended");
  const extendedIndicators = indicators.filter((i) => i.tier === "extended");
  const baselineSuppressed = baselineIndicators.reduce((n, i) => n + i.suppressed, 0);
  const extendedSuppressed = extendedIndicators.reduce((n, i) => n + i.suppressed, 0);
  const standardised = baselineIndicators.filter((i) =>
    i.standardisations.includes("Age-standardised"),
  ).length;
  const sources = dims.sources;
  const versions = manifest.tableVersions ?? {};

  return (
    <main className="max-w-3xl mx-auto w-full px-6">
      <nav className="pt-8">
        <Link href="/" className="inline-flex items-center gap-2 text-sm text-brand hover:underline underline-offset-2">
          <span aria-hidden>←</span> Back to the dashboard
        </Link>
      </nav>

      <header className="pt-8 pb-10 border-b border-rule">
        <p className="text-[12px] uppercase tracking-[0.18em] text-muted mb-4">Reference</p>
        <h1 className="text-3xl md:text-4xl">Method, data and Delta Lakehouse</h1>
        <p className="mt-4 text-[15px] leading-relaxed text-foreground">
          How each comparison is built, how the standalone Delta Lakehouse (<code>bronze</code> →{" "}
          <code>silver</code> → <code>gold</code>) reconciles and extends the official baseline, and
          the statistical rules enforced.
        </p>
        <div className="mt-5 flex flex-wrap gap-3">
          <a
            href={`${process.env.NEXT_PUBLIC_BASE_PATH ?? ""}/reports/pdf/SYSTEM_DESIGN_DOCUMENT.pdf`}
            target="_blank"
            rel="noopener noreferrer"
            className="rounded-full bg-brand text-white px-4 py-2 text-xs font-medium hover:bg-brand-dark transition-colors"
          >
            System Design Document (PDF)
          </a>
          <Link
            href="/analysis"
            className="rounded-full border border-rule bg-surface px-4 py-2 text-xs font-medium text-brand hover:bg-[#f3effa] transition-colors"
          >
            All reports, notebooks &amp; Excel audit →
          </Link>
        </div>
      </header>

      <section className="py-10 border-b border-rule space-y-4">
        <h2 className="text-2xl">Two provenance tiers</h2>
        <p className="text-[15px] leading-relaxed">
          The explorer combines{" "}
          <strong className="font-medium">{baselineIndicators.length} Whaikaha baseline measures</strong>{" "}
          across {areas.length} outcome areas ({sources.length} agency sources) with{" "}
          <strong className="font-medium">{extendedIndicators.length} extended Stats NZ SDMX API series</strong>{" "}
          adding 2017–2026 HLFS income/earnings trends and regional 2018 &amp; 2023 Census breakdowns
          across <strong className="font-medium">{dims.geos.length} geographies</strong> (National, 16
          Regional Councils, and 4 Health Regions) — {rows.length.toLocaleString()} observations in
          total.
        </p>
        {excludedIndicators.length > 0 && (
          <div className="pt-2">
            <h3 className="text-lg mb-2">
              Excluded single-arm baseline measures ({excludedIndicators.length})
            </h3>
            <p className="text-[14px] text-muted mb-3">
              These baseline measures publish only an &ldquo;All&rdquo; series with no disabled vs.
              non-disabled comparison arm, so they are omitted from the comparison explorer:
            </p>
            <ul className="list-disc pl-5 space-y-1.5 text-[14px]">
              {excludedIndicators.map((ex) => (
                <li key={ex.name}>
                  {ex.name}{" "}
                  <span className="text-muted text-[12.5px]">
                    ({ex.area} · {ex.measureType})
                  </span>
                </li>
              ))}
            </ul>
          </div>
        )}
      </section>

      <section className="py-10 border-b border-rule space-y-4">
        <h2 className="text-2xl">What the filters &amp; Census denominators do</h2>
        <p className="text-[15px] leading-relaxed">
          Every filter narrows to a single published slice; selecting an unpublished combination returns
          an empty state rather than an interpolation. On extended Census indicators, the standalone
          pipeline decodes official SDMX Data Structure Definitions and computes percentages in ANSI SQL
          from raw numerator counts divided by{" "}
          <strong className="font-medium">&ldquo;Total stated&rdquo;</strong> denominators (excluding
          unidentifiable/not-stated responses per Stats NZ convention).
        </p>
      </section>

      <section className="py-10 border-b border-rule space-y-4">
        <h2 className="text-2xl">Confidence intervals &amp; age-standardisation</h2>
        <p className="text-[15px] leading-relaxed">
          Sample survey estimates carry a 95% confidence interval shown as whiskers/bands; full-enumeration
          Census counts do not fabricate synthetic intervals. Only{" "}
          <strong className="font-medium">
            {standardised} of {baselineIndicators.length}
          </strong>{" "}
          baseline measures publish an age-standardised series — where one exists it is offered and
          selected by default. Similarly, the <strong className="font-medium">Geography</strong> filter
          appears only on measures with regional data and defaults to New Zealand.
        </p>
      </section>

      <section className="py-10 border-b border-rule space-y-4">
        <h2 className="text-2xl">Suppression</h2>
        <p className="text-[15px] leading-relaxed">
          <strong className="font-medium">{baselineSuppressed}</strong> baseline cells and{" "}
          <strong className="font-medium">{extendedSuppressed.toLocaleString()}</strong> regional/demographic
          Census cells are suppressed (<code>6,368</code> upstream Stats NZ confidentiality{" "}
          <code>OBS_STATUS = &apos;c&apos;</code> and <code>6,607</code> small-denominator slices
          with <code>Total stated &lt; 20</code> under our RR3 reliability rule). Suppressed cells
          are omitted rather than zero-filled.
        </p>
      </section>

      <section className="py-10 space-y-4">
        <h2 className="text-2xl">Sources &amp; Delta Lakehouse provenance</h2>
        <p className="text-[14px] text-muted">
          Built via <code className="text-foreground">{manifest.engine}</code> ({manifest.mode}) on{" "}
          {manifest.generatedAt} from <code className="text-foreground">{manifest.lakehouseUri ?? "lakehouse"}</code>{" "}
          (cloud-portable to Azure ADLS Gen2 <code className="text-foreground">abfss://</code>).
          {Object.keys(versions).length > 0
            ? ` Gold outcomes_mart Delta version: v${versions["gold/outcomes_mart"] ?? 0}.`
            : ""}
        </p>
        <div className="overflow-x-auto">
          <table className="data">
            <caption className="sr-only">
              Source provenance, baseline and extended row counts, and SQL reconciliation status
            </caption>
            <thead>
              <tr>
                <th scope="col">Source</th>
                <th scope="col" className="text-right">Baseline rows</th>
                <th scope="col" className="text-right">Extended rows</th>
                <th scope="col">Verification</th>
                <th scope="col" className="text-right">Reconciled</th>
              </tr>
            </thead>
            <tbody>
              {manifest.sources.map((s) => (
                <tr key={s.name}>
                  <td>{s.name}</td>
                  <td className="num">{s.baselineRows.toLocaleString()}</td>
                  <td className="num">{s.extendedRows ? s.extendedRows.toLocaleString() : "–"}</td>
                  <td>{s.verification}</td>
                  <td className="num">
                    {s.reconciliation
                      ? `${s.reconciliation.exactMatches}/${s.reconciliation.upstreamRows} exact`
                      : "–"}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </main>
  );
}
