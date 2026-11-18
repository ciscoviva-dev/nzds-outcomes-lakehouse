import Link from "next/link";
import { notFound } from "next/navigation";
import Cuts from "@/components/Cuts";
import Trend from "@/components/Trend";
import { data, formatGap, formatValue, shortArea } from "@/lib/data";

export function generateStaticParams() {
  return data.indicators.map((i) => ({ id: i.id }));
}

export default async function IndicatorPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const indicator = data.indicators.find((i) => i.id === id);
  if (!indicator) notFound();

  const i = indicator;
  const meta = [
    ["Area", shortArea(i.area)],
    ["Cohort", i.cohort ?? "—"],
    ["Period", i.period ?? "—"],
    ["Source", i.source ?? "—"],
    ["Standardisation", i.standardisation ?? "—"],
    ["Measure type", i.measureType],
  ];

  return (
    <main className="max-w-4xl mx-auto w-full px-6">
      <nav className="pt-8">
        <Link
          href="/"
          className="inline-flex items-center gap-2 text-sm text-brand hover:underline underline-offset-2"
        >
          <span aria-hidden>←</span> All indicators
        </Link>
      </nav>

      <header className="pt-8 pb-10 border-b border-rule">
        <p className="text-[12px] uppercase tracking-[0.16em] text-muted mb-3">
          {shortArea(i.area)} · {i.measureType} indicator
        </p>
        <h1 className="text-3xl md:text-4xl leading-snug">{i.name}</h1>

        {i.comparable ? (
          <div className="mt-8 grid sm:grid-cols-3 gap-6">
            <div className="border-t-2 border-brand pt-3">
              <p className="text-[11px] uppercase tracking-[0.14em] text-muted">Disabled</p>
              <p className="font-serif text-3xl text-brand mt-1">{formatValue(i.unit, i.disabled)}</p>
            </div>
            <div className="border-t-2 border-rule pt-3">
              <p className="text-[11px] uppercase tracking-[0.14em] text-muted">Non-disabled</p>
              <p className="font-serif text-3xl text-foreground mt-1">
                {formatValue(i.unit, i.nonDisabled)}
              </p>
            </div>
            <div className="border-t-2 border-rule pt-3">
              <p className="text-[11px] uppercase tracking-[0.14em] text-muted">Gap</p>
              <p className="font-serif text-3xl text-foreground mt-1">{formatGap(i.unit, i.gap)}</p>
            </div>
          </div>
        ) : (
          <p className="mt-6 text-[15px] text-muted">
            This indicator has no disabled / non-disabled split in the dataset, so no gap can be
            reported.
          </p>
        )}
      </header>

      <section className="py-10 border-b border-rule">
        <h2 className="text-xl mb-4">Where this number comes from</h2>
        <dl className="grid sm:grid-cols-2 gap-x-10 gap-y-3">
          {meta.map(([k, v]) => (
            <div key={k} className="flex justify-between gap-4 border-b border-[#eeeade] pb-2">
              <dt className="text-[13px] text-muted">{k}</dt>
              <dd className="text-[13px] text-foreground text-right">{v}</dd>
            </div>
          ))}
        </dl>
        {i.category && i.category !== "No category" ? (
          <p className="mt-4 text-[12.5px] text-muted">
            Category: <span className="text-foreground">{i.category}</span>
          </p>
        ) : null}
        {i.suppressed > 0 ? (
          <p className="mt-2 text-[12.5px] text-muted">
            {i.suppressed} cell{i.suppressed === 1 ? "" : "s"} for this indicator are suppressed for
            confidentiality and are not shown.
          </p>
        ) : null}
      </section>

      {i.series && i.series.length > 1 ? (
        <section className="py-10 border-b border-rule">
          <Trend points={i.series} unit={i.unit} label={i.name} />
        </section>
      ) : null}

      <section className="py-10">
        <h2 className="text-xl mb-4">How the gap varies</h2>
        {i.cuts ? (
          <Cuts cuts={i.cuts} unit={i.unit} period={i.period ?? ""} />
        ) : (
          <p className="text-[13px] text-muted">No breakdowns are available for this indicator.</p>
        )}
      </section>
    </main>
  );
}
