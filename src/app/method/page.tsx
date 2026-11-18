import Link from "next/link";
import { areas, dims, indicators, rows } from "@/lib/data";

export const metadata = { title: "Method & data · Outcomes Explorer" };

export default function MethodPage() {
  const suppressed = indicators.reduce((n, i) => n + i.suppressed, 0);
  const standardised = indicators.filter((i) => i.standardisations.includes("Age-standardised")).length;
  const sources = dims.sources;

  return (
    <main className="max-w-3xl mx-auto w-full px-6">
      <nav className="pt-8">
        <Link href="/" className="inline-flex items-center gap-2 text-sm text-brand hover:underline underline-offset-2">
          <span aria-hidden>←</span> Back to the dashboard
        </Link>
      </nav>

      <header className="pt-8 pb-10 border-b border-rule">
        <p className="text-[12px] uppercase tracking-[0.18em] text-muted mb-4">Reference</p>
        <h1 className="text-3xl md:text-4xl">Method and data</h1>
        <p className="mt-4 text-[15px] leading-relaxed text-foreground">
          How each comparison is built, what the filters do, and the traps in this dataset.
        </p>
      </header>

      <section className="py-10 border-b border-rule space-y-4">
        <h2 className="text-2xl">The dataset</h2>
        <p className="text-[15px] leading-relaxed">
          The NZ Disability Strategy 2026–2030 outcomes monitoring dataset: {indicators.length}{" "}
          measures across {areas.length} outcome areas, drawn from {sources.length} agency sources.
          Only rows that publish both a disabled and a non-disabled figure appear in the dashboard —{" "}
          {rows.length.toLocaleString()} published observations in total.
        </p>
      </section>

      <section className="py-10 border-b border-rule space-y-4">
        <h2 className="text-2xl">What the filters do</h2>
        <p className="text-[15px] leading-relaxed">
          Every filter narrows to a single published slice. The chart then plots that slice across
          dates — disabled and non-disabled side by side. Selecting a combination a source never
          published produces an empty state rather than an interpolation, because nothing here is
          modelled: the dashboard only re-displays published cells.
        </p>
      </section>

      <section className="py-10 border-b border-rule space-y-4">
        <h2 className="text-2xl">Confidence intervals</h2>
        <p className="text-[15px] leading-relaxed">
          Most estimates carry a 95% confidence interval in the source data; whiskers show it on the
          chart and the table lists the bounds. Where whiskers overlap, the difference between
          disabled and non-disabled people may not be real. The dashboard shows the intervals rather
          than applying a significance test, because Stats NZ&apos;s design-based tests cannot be
          reproduced from rounded bounds.
        </p>
      </section>

      <section className="py-10 border-b border-rule space-y-4">
        <h2 className="text-2xl">Age-standardisation</h2>
        <p className="text-[15px] leading-relaxed">
          Disability rises with age, so raw comparisons can hide a real gap. Only{" "}
          <strong className="font-medium">{standardised} of {indicators.length}</strong> measures
          publish an age-standardised series. Where one exists it is offered in the Standardisation
          filter and selected by default; elsewhere the comparison is unstandardised and labelled as
          such. There is deliberately no site-wide “standardised” switch, because for most measures
          it would misrepresent the data.
        </p>
      </section>

      <section className="py-10 border-b border-rule space-y-4">
        <h2 className="text-2xl">Suppression</h2>
        <p className="text-[15px] leading-relaxed">
          {suppressed} cells are suppressed for confidentiality, all of them in the disabled cohort
          and disproportionately affecting Pacific peoples. Suppressed cells are omitted rather than
          plotted as zero, so a missing group usually means suppression.
        </p>
      </section>

      <section className="py-10">
        <h2 className="text-2xl mb-4">Sources</h2>
        <ul className="grid sm:grid-cols-2 gap-x-8 gap-y-1.5">
          {sources.map((s) => (
            <li key={s} className="text-[13px] text-muted">
              {s}
            </li>
          ))}
        </ul>
      </section>
    </main>
  );
}
