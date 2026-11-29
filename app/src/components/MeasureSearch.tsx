"use client";

import Link from "next/link";
import { useMemo, useState } from "react";

export interface SearchableMeasure {
  id: string;
  name: string;
  area: string;
  measureType: string;
  tier?: "baseline" | "extended";
  hasRegional?: boolean;
  source: string;
}

export default function MeasureSearch({ measures }: { measures: SearchableMeasure[] }) {
  const [query, setQuery] = useState("");
  const q = query.trim().toLowerCase();

  const matches = useMemo(() => {
    if (!q) return [];
    return measures.filter(
      (m) =>
        m.name.toLowerCase().includes(q) ||
        m.area.toLowerCase().includes(q) ||
        m.source.toLowerCase().includes(q) ||
        (q === "regional" && m.hasRegional) ||
        (q === "extended" && m.tier === "extended") ||
        (q === "baseline" && m.tier !== "extended"),
    );
  }, [measures, q]);

  return (
    <div className="mb-8">
      <label htmlFor="measure-search" className="block text-[12px] uppercase tracking-[0.14em] text-muted mb-2">
        Find a measure
      </label>
      <div className="relative max-w-xl">
        <input
          id="measure-search"
          type="search"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Search by keyword, area, source, or 'regional' / 'extended'…"
          className="w-full rounded-xl border border-rule bg-surface px-4 py-2.5 text-[14px] text-foreground placeholder:text-muted"
        />
      </div>

      <p aria-live="polite" className="sr-only">
        {q ? `${matches.length} measure${matches.length === 1 ? "" : "s"} matching ${query}.` : ""}
      </p>

      {q && (
        <div className="mt-3 rounded-xl border border-rule bg-surface p-3 max-w-2xl">
          {matches.length === 0 ? (
            <p className="text-[13.5px] text-muted py-2 px-1">
              No measures match &ldquo;{query}&rdquo;.
            </p>
          ) : (
            <ul className="divide-y divide-[#eeeade] max-h-72 overflow-y-auto">
              {matches.map((m) => (
                <li key={m.id}>
                  <Link
                    href={`/measure/${m.id}`}
                    className="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1 py-2.5 px-2 rounded hover:bg-[#f8f6ec] transition-colors group"
                  >
                    <span className="text-[13.5px] text-foreground group-hover:text-brand">
                      {m.name}
                    </span>
                    <span className="text-[11.5px] text-muted shrink-0">
                      {m.area} · {m.tier === "extended" ? "Extended API" : m.measureType}
                      {m.hasRegional ? " · Regional" : ""}
                    </span>
                  </Link>
                </li>
              ))}
            </ul>
          )}
        </div>
      )}
    </div>
  );
}
