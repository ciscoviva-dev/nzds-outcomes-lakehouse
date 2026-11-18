"use client";

import { useMemo, useState } from "react";
import Link from "next/link";
import { formatGap, formatValue, type Indicator, shortArea } from "@/lib/data";

type Sort = "gap" | "name" | "rate";

export default function Explorer({
  indicators,
  areas,
}: {
  indicators: Indicator[];
  areas: string[];
}) {
  const [query, setQuery] = useState("");
  const [area, setArea] = useState("All");
  const [sort, setSort] = useState<Sort>("gap");
  const [asTable, setAsTable] = useState(false);

  const rows = useMemo(() => {
    const q = query.trim().toLowerCase();
    const filtered = indicators.filter(
      (i) =>
        (area === "All" || i.area === area) &&
        (!q || i.name.toLowerCase().includes(q) || (i.source ?? "").toLowerCase().includes(q)),
    );
    // percentages first — a $ gap and a percentage-point gap are not comparable, so they
    // are never interleaved in the same ranking
    const unitRank = (i: Indicator) => (/percentage/i.test(i.unit) ? 0 : 1);
    const sorted = [...filtered];
    if (sort === "gap")
      sorted.sort(
        (a, b) => unitRank(a) - unitRank(b) || Math.abs(b.gap ?? 0) - Math.abs(a.gap ?? 0),
      );
    if (sort === "rate")
      sorted.sort((a, b) => unitRank(a) - unitRank(b) || (b.disabled ?? 0) - (a.disabled ?? 0));
    if (sort === "name") sorted.sort((a, b) => a.name.localeCompare(b.name));
    return sorted;
  }, [indicators, query, area, sort]);

  return (
    <div>
      {/* controls */}
      <div className="flex flex-wrap items-end gap-x-6 gap-y-4 mb-6">
        <div className="min-w-[240px] flex-1 max-w-[340px]">
          <label htmlFor="q" className="block text-[11px] uppercase tracking-[0.14em] text-muted mb-1.5">
            Search indicators
          </label>
          <input
            id="q"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="e.g. employed, housing, distress"
            className="w-full bg-surface border border-rule rounded-lg px-3 py-2 text-[13px] placeholder:text-[#9ca3af]"
          />
        </div>

        <div>
          <label htmlFor="sort" className="block text-[11px] uppercase tracking-[0.14em] text-muted mb-1.5">
            Sort by
          </label>
          <select
            id="sort"
            value={sort}
            onChange={(e) => setSort(e.target.value as Sort)}
            className="bg-surface border border-rule rounded-lg px-3 py-2 text-[13px]"
          >
            <option value="gap">Size of gap</option>
            <option value="rate">Disabled rate</option>
            <option value="name">Name (A–Z)</option>
          </select>
        </div>

        <div className="ml-auto">
          <span className="block text-[11px] uppercase tracking-[0.14em] text-muted mb-1.5">Display</span>
          <div className="flex rounded-full border border-rule overflow-hidden">
            {[
              { v: false, l: "Chart" },
              { v: true, l: "Table" },
            ].map((o) => (
              <button
                key={o.l}
                onClick={() => setAsTable(o.v)}
                aria-pressed={asTable === o.v}
                className={`px-4 py-2 text-[13px] transition-colors ${
                  asTable === o.v ? "bg-brand text-white" : "bg-surface text-brand hover:bg-[#f3effa]"
                }`}
              >
                {o.l}
              </button>
            ))}
          </div>
        </div>
      </div>

      {/* area filter */}
      <div className="flex flex-wrap gap-2 mb-5">
        {["All", ...areas].map((a) => (
          <button
            key={a}
            onClick={() => setArea(a)}
            aria-pressed={area === a}
            className={`px-3.5 py-1.5 rounded-full text-[12px] border transition-colors ${
              area === a
                ? "bg-brand text-white border-brand"
                : "bg-surface border-rule text-brand hover:bg-[#f3effa]"
            }`}
          >
            {a === "All" ? "All areas" : shortArea(a)}
          </button>
        ))}
      </div>

      <p className="text-[12px] text-muted mb-4" aria-live="polite">
        {rows.length} of {indicators.length} indicators
        {area !== "All" ? ` in ${shortArea(area)}` : ""}
        {" · "}percentage-point gaps are ranked first; dollar and rating indicators follow
      </p>

      {asTable ? (
        <div className="overflow-x-auto rounded-xl border border-rule">
          <table className="data">
            <caption className="sr-only">
              Disabled and non-disabled outcome rates with the gap, by indicator
            </caption>
            <thead>
              <tr>
                <th scope="col">Indicator</th>
                <th scope="col">Area</th>
                <th scope="col">Cohort</th>
                <th scope="col">Period</th>
                <th scope="col" className="text-right">Disabled</th>
                <th scope="col" className="text-right">Non-disabled</th>
                <th scope="col" className="text-right">Gap</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((i) => (
                <tr key={i.id}>
                  <td>
                    <Link className="prose-link" href={`/indicator/${i.id}`}>
                      {i.name}
                    </Link>
                  </td>
                  <td>{shortArea(i.area)}</td>
                  <td>{i.cohort}</td>
                  <td>{i.period}</td>
                  <td className="num">{formatValue(i.unit, i.disabled)}</td>
                  <td className="num">{formatValue(i.unit, i.nonDisabled)}</td>
                  <td className="num">{formatGap(i.unit, i.gap)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : (
        <ul className="space-y-1">
          {rows.map((i) => {
            const scale = /percentage/i.test(i.unit)
              ? 100
              : Math.max(i.disabled ?? 0, i.nonDisabled ?? 0, 1);
            return (
              <li key={i.id}>
                <Link
                  href={`/indicator/${i.id}`}
                  className="block rounded-xl border border-transparent hover:border-rule hover:bg-surface px-4 py-3 -mx-4 transition-colors group"
                >
                  <div className="flex flex-wrap items-baseline justify-between gap-x-6 gap-y-1">
                    <span className="text-[14px] font-medium text-foreground group-hover:text-brand transition-colors">
                      {i.name}
                    </span>
                    <span className="text-[13px] tabular-nums text-foreground shrink-0">
                      {formatGap(i.unit, i.gap)}
                    </span>
                  </div>

                  <div className="mt-2 grid grid-cols-[1fr_auto] gap-4 items-center">
                    <div className="space-y-1">
                      <div className="relative h-2 bg-[#f1efe8] rounded-sm overflow-hidden">
                        <div
                          className="h-full bg-brand"
                          style={{ width: `${((i.disabled ?? 0) / scale) * 100}%` }}
                        />
                      </div>
                      <div className="relative h-2 bg-[#f1efe8] rounded-sm overflow-hidden">
                        <div
                          className="h-full bg-[#9ca3af]"
                          style={{ width: `${((i.nonDisabled ?? 0) / scale) * 100}%` }}
                        />
                      </div>
                    </div>
                    <div className="text-[11px] tabular-nums text-muted leading-5 text-right">
                      <div>{formatValue(i.unit, i.disabled)}</div>
                      <div>{formatValue(i.unit, i.nonDisabled)}</div>
                    </div>
                  </div>

                  <p className="mt-1.5 text-[11px] text-muted">
                    {shortArea(i.area)} · {i.cohort} · {i.period} ·{" "}
                    {i.standardisation === "Age-standardised" ? "age-standardised" : "unstandardised"}
                    {i.periods > 1 ? ` · ${i.periods} periods` : ""}
                  </p>
                </Link>
              </li>
            );
          })}
        </ul>
      )}
    </div>
  );
}
