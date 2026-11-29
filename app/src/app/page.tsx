import Link from "next/link";
import MeasureSearch from "@/components/MeasureSearch";
import { areaSlug, areas, dims, indicators, rows } from "@/lib/data";

export default function Home() {
  const baselineCount = indicators.filter((i) => i.tier !== "extended").length;
  const extendedCount = indicators.filter((i) => i.tier === "extended").length;

  const byArea = areas.map((a) => {
    const inArea = indicators.filter((i) => i.area === a);
    return {
      area: a,
      slug: areaSlug(a),
      count: inArea.length,
      primary: inArea.filter((i) => i.measureType === "Primary").length,
      extended: inArea.filter((i) => i.tier === "extended").length,
    };
  });

  const searchable = indicators.map((i) => ({
    id: i.id,
    name: i.name,
    area: i.area,
    measureType: i.measureType,
    tier: i.tier,
    hasRegional: (i.geographies?.length ?? 1) > 1,
    source: i.sources.join("; "),
  }));

  return (
    <main className="max-w-6xl mx-auto w-full px-6">
      <section className="pt-16 pb-12 border-b border-rule">
        <p className="text-[12px] uppercase tracking-[0.18em] text-muted mb-4">
          Baseline &amp; Delta Lakehouse Explorer · 2026–2030
        </p>
        <h1 className="text-4xl md:text-6xl max-w-4xl leading-[1.1]">
          New Zealand Disability Strategy
          <br />
          <span className="text-brand">outcomes monitoring dashboard</span>
        </h1>
        <p className="mt-6 text-lg text-foreground max-w-3xl leading-relaxed">
          How outcomes differ between disabled and non-disabled people across{" "}
          {baselineCount} official baseline measures and {extendedCount} extended Stats NZ API series —
          with filters for geography ({dims.geos.length} regions), age, ethnicity, gender and period.
        </p>

        <div className="mt-8 flex flex-wrap gap-3">
          <Link
            href={`/area/${areaSlug("Employment")}`}
            className="rounded-full bg-brand text-white px-5 py-2.5 text-sm hover:bg-brand-dark transition-colors"
          >
            Start with Employment
          </Link>
          <Link
            href="/analysis"
            className="rounded-full border border-brand bg-[#f6f3fb] px-5 py-2.5 text-sm text-brand hover:bg-[#ebe4f7] transition-colors"
          >
            Analysis, PDFs &amp; Excel
          </Link>
          <Link
            href="/method"
            className="rounded-full border border-rule bg-surface px-5 py-2.5 text-sm text-brand hover:bg-[#f3effa] transition-colors"
          >
            Method &amp; lakehouse
          </Link>
        </div>

        <dl className="grid grid-cols-2 md:grid-cols-4 gap-6 mt-12">
          {[
            { v: `${baselineCount} + ${extendedCount}`, l: "baseline + extended measures" },
            { v: String(dims.geos.length), l: "geographies" },
            { v: String(dims.sources.length), l: "data sources" },
            { v: rows.length.toLocaleString(), l: "lakehouse observations" },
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
        <MeasureSearch measures={searchable} />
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
                  {a.extended > 0 ? ` · ${a.extended} extended API` : ""}
                </p>
                <p className="mt-4 text-[12px] text-brand">View measures →</p>
              </Link>
            </li>
          ))}
        </ul>
      </section>

      <section className="py-12 border-t border-rule">
        <div className="rounded-xl border border-rule bg-[#f8f6ec] p-5">
          <h2 className="font-serif text-brand text-lg mb-2">What this replaces &amp; extends</h2>
          <p className="text-[13.5px] leading-relaxed max-w-3xl">
            The existing dashboard is a Power BI report with no accessible table alternative, no deep
            links, and national-only slices. This build pairs an accessible HTML/SVG explorer with a
            cloud-portable Python + Delta Lakehouse pipeline (`bronze` → `silver` → `gold`), preserving
            all 45 official Whaikaha baseline measures while adding multi-year HLFS history and regional
            2018/2023 Census breakdowns via the Stats NZ SDMX API.
          </p>
        </div>
      </section>
    </main>
  );
}
