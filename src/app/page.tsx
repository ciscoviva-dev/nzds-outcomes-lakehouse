import Link from "next/link";
import Explorer from "@/components/Explorer";
import { comparable, data } from "@/lib/data";

export default function Home() {
  const areas = [...new Set(comparable.map((i) => i.area))].sort();

  return (
    <main className="max-w-6xl mx-auto w-full px-6">
      <section className="pt-16 pb-12 border-b border-rule">
        <p className="text-[12px] uppercase tracking-[0.18em] text-muted mb-4">
          NZ Disability Strategy 2026–2030 · outcomes monitoring
        </p>
        <h1 className="text-4xl md:text-5xl max-w-3xl">
          How outcomes differ for disabled people
        </h1>
        <p className="mt-5 text-lg text-foreground max-w-3xl leading-relaxed">
          {comparable.length} indicators across {areas.length} outcome areas, each comparing disabled
          and non-disabled people on the same survey, period and age band. Select an indicator to see
          its trend and how the gap varies by age, gender and ethnicity.
        </p>

        <dl className="grid grid-cols-2 md:grid-cols-4 gap-6 mt-10">
          {[
            { v: String(comparable.length), l: "comparable indicators" },
            { v: String(areas.length), l: "outcome areas" },
            { v: String(data.meta.sources), l: "data sources" },
            { v: data.meta.rows.toLocaleString(), l: "rows in the dataset" },
          ].map((s) => (
            <div key={s.l} className="border-t-2 border-brand pt-3">
              <dd className="font-serif text-3xl text-brand">{s.v}</dd>
              <dt className="text-[12px] uppercase tracking-[0.14em] text-muted mt-1">{s.l}</dt>
            </div>
          ))}
        </dl>
      </section>

      <section className="py-12">
        <div className="mb-6 flex flex-wrap items-baseline justify-between gap-3">
          <h2 className="text-2xl">Explore the indicators</h2>
          <p className="text-[12px] text-muted max-w-md">
            Gap = disabled rate minus non-disabled rate, in the indicator&apos;s own unit. Whether a
            gap is an advantage depends on the measure — a higher employment rate is better, a higher
            unmet-need rate is worse. See{" "}
            <Link className="prose-link" href="/method">
              method
            </Link>
            .
          </p>
        </div>

        <Explorer indicators={comparable} areas={areas} />

        <div className="mt-10 rounded-xl border border-rule bg-[#f8f6ec] p-5">
          <h2 className="font-serif text-brand text-lg mb-2">Reading this honestly</h2>
          <ul className="space-y-2 text-[13.5px] leading-relaxed">
            <li>
              <strong className="font-medium">Cohorts are matched.</strong> Disabled and non-disabled
              figures come from the same source, period and age band. Where a source publishes an
              age-standardised series, that is used and labelled.
            </li>
            <li>
              <strong className="font-medium">Periods differ between indicators.</strong> Some are
              2025 quarterly, some 2023/24 annual, some pooled over years. Each row shows its period.
            </li>
            <li>
              <strong className="font-medium">Not every indicator is comparable.</strong>{" "}
              {data.meta.indicators - data.meta.comparable} of {data.meta.indicators} have no
              disabled / non-disabled split and are excluded here.
            </li>
            <li>
              <strong className="font-medium">Suppression bites unevenly.</strong>{" "}
              {data.meta.suppressedCells} cells are suppressed for confidentiality — all of them in the
              disabled cohort, disproportionately Pacific peoples.
            </li>
          </ul>
        </div>
      </section>
    </main>
  );
}
