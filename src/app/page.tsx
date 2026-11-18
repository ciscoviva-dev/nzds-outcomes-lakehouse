import Link from "next/link";
import { areaSlug, areas, dims, indicators, rows } from "@/lib/data";

export default function Home() {
  const byArea = areas.map((a) => ({
    area: a,
    slug: areaSlug(a),
    count: indicators.filter((i) => i.area === a).length,
    primary: indicators.filter((i) => i.area === a && i.measureType === "Primary").length,
  }));

  return (
    <main className="max-w-6xl mx-auto w-full px-6">
      <section className="pt-16 pb-12 border-b border-rule">
        <p className="text-[12px] uppercase tracking-[0.18em] text-muted mb-4">
          Baseline report · 2026–2030
        </p>
        <h1 className="text-4xl md:text-6xl max-w-4xl leading-[1.1]">
          New Zealand Disability Strategy
          <br />
          <span className="text-brand">outcomes monitoring dashboard</span>
        </h1>
        <p className="mt-6 text-lg text-foreground max-w-3xl leading-relaxed">
          How outcomes differ between disabled and non-disabled people across{" "}
          {indicators.length} measures and {areas.length} outcome areas — with the published 95%
          confidence intervals, and filters for age, ethnicity, gender and period.
        </p>

        <div className="mt-8 flex flex-wrap gap-3">
          <Link
            href={`/area/${areaSlug("Health")}`}
            className="rounded-full bg-brand text-white px-5 py-2.5 text-sm hover:bg-brand-dark transition-colors"
          >
            Start with Health
          </Link>
          <Link
            href="/method"
            className="rounded-full border border-rule bg-surface px-5 py-2.5 text-sm text-brand hover:bg-[#f3effa] transition-colors"
          >
            Method &amp; data
          </Link>
        </div>

        <dl className="grid grid-cols-2 md:grid-cols-4 gap-6 mt-12">
          {[
            { v: String(indicators.length), l: "measures" },
            { v: String(areas.length), l: "outcome areas" },
            { v: String(dims.sources.length), l: "data sources" },
            { v: rows.length.toLocaleString(), l: "published observations" },
          ].map((s) => (
            <div key={s.l} className="border-t-2 border-brand pt-3">
              <dd className="font-serif text-3xl text-brand">{s.v}</dd>
              <dt className="text-[12px] uppercase tracking-[0.14em] text-muted mt-1">{s.l}</dt>
            </div>
          ))}
        </dl>
      </section>

      <section className="py-12">
        <h2 className="text-2xl mb-6">Browse by outcome area</h2>
        <ul className="grid sm:grid-cols-2 lg:grid-cols-3 gap-4">
          {byArea.map((a) => (
            <li key={a.slug}>
              <Link
                href={`/area/${a.slug}`}
                className="block h-full rounded-2xl border border-rule bg-surface p-5 hover:border-brand transition-colors group"
              >
                <p className="font-serif text-lg text-brand group-hover:underline underline-offset-2">
                  {a.area}
                </p>
                <p className="text-[12.5px] text-muted mt-1">
                  {a.count} measure{a.count === 1 ? "" : "s"} · {a.primary} primary
                </p>
                <p className="mt-4 text-[12px] text-brand">View measures →</p>
              </Link>
            </li>
          ))}
        </ul>
      </section>

      <section className="py-12 border-t border-rule">
        <div className="rounded-xl border border-rule bg-[#f8f6ec] p-5">
          <h2 className="font-serif text-brand text-lg mb-2">What this replaces</h2>
          <p className="text-[13.5px] leading-relaxed max-w-3xl">
            The existing dashboard is a Power BI report embedded in a page, with no accessible table
            alternative and no way to cite a figure. This build renders the same comparisons as
            semantic HTML and SVG: every chart has a table view, every number is a linkable URL, and
            the filters are keyboard-operable.
          </p>
        </div>
      </section>
    </main>
  );
}
