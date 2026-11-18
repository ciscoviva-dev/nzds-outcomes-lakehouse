import Link from "next/link";
import { data } from "@/lib/data";

export const metadata = { title: "Method & data · Outcomes Explorer" };

export default function MethodPage() {
  const notComparable = data.indicators.filter((i) => !i.comparable);

  return (
    <main className="max-w-3xl mx-auto w-full px-6">
      <nav className="pt-8">
        <Link href="/" className="inline-flex items-center gap-2 text-sm text-brand hover:underline underline-offset-2">
          <span aria-hidden>←</span> Back to the explorer
        </Link>
      </nav>

      <header className="pt-8 pb-10 border-b border-rule">
        <p className="text-[12px] uppercase tracking-[0.18em] text-muted mb-4">Reference</p>
        <h1 className="text-3xl md:text-4xl">Method and data</h1>
        <p className="mt-4 text-[15px] leading-relaxed text-foreground">
          How each comparison is built, what has been excluded, and the traps this dataset sets.
        </p>
      </header>

      <section className="py-10 border-b border-rule space-y-4">
        <h2 className="text-2xl">The dataset</h2>
        <p className="text-[15px] leading-relaxed">
          {data.meta.rows.toLocaleString()} rows from {data.meta.sources} agency sources, covering{" "}
          {data.meta.indicators} indicators across {data.meta.areas.length} outcome areas. Each row is
          one indicator value sliced by gender, age, ethnicity, disability status and period.
        </p>
        <p className="text-[15px] leading-relaxed">
          <strong className="font-medium">{data.meta.comparable} indicators</strong> publish both a
          disabled and a non-disabled figure and can be compared. The remaining{" "}
          {notComparable.length} have no comparison arm and appear only in the method notes below.
        </p>
      </section>

      <section className="py-10 border-b border-rule space-y-4">
        <h2 className="text-2xl">How the headline comparison is chosen</h2>
        <p className="text-[15px] leading-relaxed">
          For every indicator the build script picks the <em>same</em> source, period, age band,
          standardisation and category for both groups, then applies these preferences:
        </p>
        <ol className="space-y-2 text-[15px] leading-relaxed list-decimal ml-5">
          <li>
            <strong className="font-medium">Age band:</strong> 15–64 first, then 15+, then whichever
            single band has both arms.
          </li>
          <li>
            <strong className="font-medium">Standardisation:</strong> age-standardised where the
            source publishes it, otherwise unstandardised.
          </li>
          <li>
            <strong className="font-medium">Category:</strong> the overall category where one exists
            (for example “any offence”), otherwise the first category with both arms.
          </li>
          <li>
            <strong className="font-medium">Period:</strong> the latest available.
          </li>
        </ol>
        <p className="text-[15px] leading-relaxed">
          Every rule is applied to both groups identically — the two numbers on an indicator page
          always come from the same row set.
        </p>
      </section>

      <section className="py-10 border-b border-rule space-y-4">
        <h2 className="text-2xl">Age-standardisation, and why it matters here</h2>
        <p className="text-[15px] leading-relaxed">
          Disability rises steeply with age, so a raw 15+ comparison between two populations with
          different age structures can hide a real gap. Only <strong className="font-medium">5 of the
          50 indicators</strong> publish an age-standardised series — all from the New Zealand Crime
          and Victims Survey.
        </p>
        <p className="text-[15px] leading-relaxed">
          Where it exists, this explorer uses it and labels it. Where it does not, the comparison is
          unstandardised and labelled as such. That is why the site does not offer a global
          “age-standardised” toggle: for 90% of indicators it would be a lie.
        </p>
        <p className="text-[15px] leading-relaxed">
          The clearest illustration is crime victimisation in 2024. Unadjusted, disabled and
          non-disabled adults look almost identical (30.0% vs 29.4%). Age-standardised, the gap is
          39.6% vs 29.3% — about 10 percentage points.
        </p>
      </section>

      <section className="py-10 border-b border-rule space-y-4">
        <h2 className="text-2xl">Suppression</h2>
        <p className="text-[15px] leading-relaxed">
          {data.meta.suppressedCells} cells are suppressed (marked “S”) for confidentiality. All of
          them fall in the disabled cohort, and Pacific peoples are affected most. Suppressed cells are
          omitted rather than shown as zero, so a missing group in a breakdown is usually suppression,
          not an absence of data.
        </p>
      </section>

      <section className="py-10 border-b border-rule space-y-4">
        <h2 className="text-2xl">What this cannot tell you</h2>
        <ul className="space-y-2.5 text-[15px] leading-relaxed list-disc ml-5">
          <li>
            <strong className="font-medium">No causation.</strong> A gap is a difference, not an effect
            of disability.
          </li>
          <li>
            <strong className="font-medium">No confidence intervals in the comparison view.</strong>{" "}
            Most estimates carry 95% bounds in the source data; small differences may not be real.
          </li>
          <li>
            <strong className="font-medium">Periods are not aligned.</strong> Indicators run on
            different cycles. Comparing “the gap in employment” with “the gap in housing” compares
            different years.
          </li>
          <li>
            <strong className="font-medium">Aggregate data only.</strong> No intersectional cut that
            the source did not publish can be computed — for example disabled Māori women aged 45–64.
          </li>
        </ul>
      </section>

      <section className="py-10">
        <h2 className="text-2xl mb-4">Not comparable</h2>
        <p className="text-[15px] leading-relaxed mb-4">
          These indicators publish no disabled / non-disabled split, so they are excluded from the
          explorer:
        </p>
        <ul className="space-y-1.5">
          {notComparable.map((i) => (
            <li key={i.id} className="text-[13.5px] text-muted">
              <span className="text-foreground">{i.name}</span> — {i.sources.join(", ")}
            </li>
          ))}
        </ul>
      </section>
    </main>
  );
}
