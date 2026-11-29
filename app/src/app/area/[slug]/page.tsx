import Link from "next/link";
import { notFound } from "next/navigation";
import { areaFromSlug, areaSlug, areas, indicators } from "@/lib/data";

export function generateStaticParams() {
  return areas.map((a) => ({ slug: areaSlug(a) }));
}

export default async function AreaPage({ params }: { params: Promise<{ slug: string }> }) {
  const { slug } = await params;
  const area = areaFromSlug(slug);
  if (!area) notFound();

  const measures = indicators.filter((i) => i.area === area);
  const baselineMeasures = measures.filter((i) => i.tier !== "extended");
  const primary = baselineMeasures.filter((i) => i.measureType === "Primary");
  const supporting = baselineMeasures.filter((i) => i.measureType === "Supporting");
  const extended = measures.filter((i) => i.tier === "extended");

  const List = ({ items }: { items: typeof measures }) => (
    <ul className="divide-y divide-[#eeeade] border-y border-[#eeeade]">
      {items.map((m) => {
        const hasRegional = (m.geographies?.length ?? 1) > 1;
        return (
          <li key={m.id}>
            <Link
              href={`/measure/${m.id}`}
              className="flex flex-wrap items-baseline justify-between gap-x-6 gap-y-1 py-3.5 px-2 -mx-2 rounded hover:bg-surface transition-colors group"
            >
              <span className="text-[14px] text-foreground group-hover:text-brand transition-colors">
                {m.name}
              </span>
              <span className="sr-only"> — </span>
              <span className="flex items-center gap-2 text-[11.5px] text-muted shrink-0">
                {hasRegional ? (
                  <span className="rounded-full border border-[#a7f3d0] bg-[#ecfdf5] px-2 py-0.5 text-[10.5px] font-medium text-[#065f46]">
                    {m.geographies?.length} regions
                  </span>
                ) : null}
                <span>
                  {m.dates.length} period{m.dates.length === 1 ? "" : "s"} ·{" "}
                  {m.sources[0].split(" - ").pop()}
                </span>
              </span>
            </Link>
          </li>
        );
      })}
    </ul>
  );

  return (
    <main className="max-w-4xl mx-auto w-full px-6">
      <nav className="pt-8 flex items-center gap-2 text-sm">
        <Link href="/" className="text-brand hover:underline underline-offset-2">
          Home
        </Link>
        <span aria-hidden className="text-muted">/</span>
        <span className="text-muted">{area}</span>
      </nav>

      <header className="pt-8 pb-8 border-b border-rule">
        <h1 className="text-3xl md:text-4xl">{area}</h1>
        <p className="mt-3 text-[15px] text-muted">
          {measures.length} measures · {primary.length} primary, {supporting.length} supporting
          {extended.length > 0 ? `, ${extended.length} extended Stats NZ API` : ""}
        </p>
      </header>

      {primary.length > 0 && (
        <section className="py-8">
          <h2 className="text-xl mb-4">Primary measures (Whaikaha baseline)</h2>
          <List items={primary} />
        </section>
      )}

      {supporting.length > 0 && (
        <section className="py-8">
          <h2 className="text-xl mb-4">Supporting measures (Whaikaha baseline)</h2>
          <List items={supporting} />
        </section>
      )}

      {extended.length > 0 && (
        <section className="py-8">
          <div className="flex flex-wrap items-baseline justify-between gap-2 mb-4">
            <h2 className="text-xl">Extended series (Stats NZ SDMX API)</h2>
            <span className="text-[12px] text-muted">
              Multi-year &amp; regional marts from Delta Lakehouse
            </span>
          </div>
          <List items={extended} />
        </section>
      )}
    </main>
  );
}
