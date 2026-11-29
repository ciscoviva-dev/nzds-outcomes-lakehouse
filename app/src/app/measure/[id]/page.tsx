import Link from "next/link";
import { notFound } from "next/navigation";
import MeasureDashboard from "@/components/MeasureDashboard";
import { areaSlug, byId, indicators } from "@/lib/data";

export function generateStaticParams() {
  return indicators.map((i) => ({ id: i.id }));
}

export default async function MeasurePage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const indicator = byId(id);
  if (!indicator) notFound();

  const index = indicators.findIndex((i) => i.id === id);

  return (
    <main className="max-w-6xl mx-auto w-full px-6">
      <nav className="pt-8 flex flex-wrap items-center gap-2 text-sm">
        <Link href="/" className="text-brand hover:underline underline-offset-2">
          Home
        </Link>
        <span aria-hidden className="text-muted">/</span>
        <Link
          href={`/area/${areaSlug(indicator.area)}`}
          className="text-brand hover:underline underline-offset-2"
        >
          {indicator.area}
        </Link>
        <span aria-hidden className="text-muted">/</span>
        <span className="text-muted truncate max-w-[320px]">{indicator.name}</span>
      </nav>

      <header className="pt-6 pb-6">
        <h1 className="text-2xl md:text-3xl leading-snug max-w-3xl">{indicator.name}</h1>
        <p className="mt-2 text-[13px] text-muted">
          {indicator.measureType} measure · {indicator.sources.join("; ")}
        </p>
      </header>

      <MeasureDashboard indicator={indicator} index={index} />

      <div className="py-10 flex flex-wrap gap-3">
        <Link
          href={`/area/${areaSlug(indicator.area)}`}
          className="rounded-full border border-rule bg-surface px-4 py-2 text-sm text-brand hover:bg-[#f3effa] transition-colors"
        >
          ← Back to {indicator.area}
        </Link>
        <Link
          href="/method"
          className="rounded-full border border-rule bg-surface px-4 py-2 text-sm text-brand hover:bg-[#f3effa] transition-colors"
        >
          Method &amp; data
        </Link>
      </div>
    </main>
  );
}
