"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import Chart from "./Chart";
import {
  buildCsv,
  defaultFilter,
  filterToSearchParams,
  formatGap,
  formatValue,
  isPercent,
  searchParamsToFilter,
  slice,
  type Filter,
  type Indicator,
} from "@/lib/data";

export default function MeasureDashboard({
  indicator,
  index,
}: {
  indicator: Indicator;
  index: number;
}) {
  const defaults = useMemo(() => defaultFilter(index), [index]);
  const [f, setF] = useState<Filter>(defaults);
  const [asTable, setAsTable] = useState(false);
  const mounted = useRef(false);

  const geos = indicator.geographies ?? ["New Zealand"];
  const isExtended = indicator.tier === "extended";
  const decimals = /hourly dollar/i.test(indicator.unit) ? 2 : 1;
  const factor = 10 ** decimals;

  // Hydrate URL query parameters on mount so static prerendering stays intact.
  useEffect(() => {
    const parsed = searchParamsToFilter(window.location.search, indicator, defaults);
    setF(parsed.filter);
    setAsTable(parsed.asTable);
    mounted.current = true;
  }, [indicator, defaults]);

  useEffect(() => {
    if (!mounted.current) return;
    const qs = filterToSearchParams(f, defaults, asTable);
    const nextUrl = `${window.location.pathname}${qs}`;
    if (`${window.location.pathname}${window.location.search}` !== nextUrl) {
      window.history.replaceState(null, "", nextUrl);
    }
  }, [f, defaults, asTable]);

  const data = useMemo(() => slice(index, f), [index, f]);
  const hasData = data.disabled.length > 0 || data.nonDisabled.length > 0;

  const seriesDates = useMemo(
    () => [...new Set([...data.disabled, ...data.nonDisabled].map((p) => p.date))],
    [data],
  );

  const headline = useMemo(() => {
    const last = seriesDates[seriesDates.length - 1];
    if (!last) return null;
    const d = data.disabled.find((p) => p.date === last);
    const n = data.nonDisabled.find((p) => p.date === last);
    return {
      date: last,
      disabled: d?.value,
      nonDisabled: n?.value,
      gap: d && n ? Math.round((d.value - n.value) * factor) / factor : null,
    };
  }, [data, seriesDates, factor]);

  const set = <K extends keyof Filter>(k: K, v: Filter[K]) => setF((prev) => ({ ...prev, [k]: v }));

  const downloadCsv = () => {
    if (!hasData) return;
    const csv = buildCsv(indicator, f, data);
    const blob = new Blob([csv], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `${indicator.id}.csv`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const select = (label: string, value: string, options: string[], onChange: (v: string) => void) =>
    options.length > 1 ? (
      <label className="block">
        <span className="block text-[11px] uppercase tracking-[0.12em] text-[#cfe3e8] mb-1.5">{label}</span>
        <select
          value={value}
          onChange={(e) => onChange(e.target.value)}
          className="w-full rounded-md bg-white text-[13px] text-foreground px-2.5 py-2 border border-[#3f7683]"
        >
          {options.map((o) => (
            <option key={o} value={o}>
              {o}
            </option>
          ))}
        </select>
      </label>
    ) : null;

  const pct = isPercent(indicator.unit);
  const prep = pct ? "of" : "for";

  const dataTable = (
    <div className="overflow-x-auto mt-4">
      <table className="data">
        <caption className="sr-only">
          {indicator.name} ({f.geography}): disabled and non-disabled values with 95% confidence bounds and gap
        </caption>
        <thead>
          <tr>
            <th scope="col">Date</th>
            <th scope="col" className="text-right">Disabled</th>
            <th scope="col" className="text-right">95% CI</th>
            <th scope="col" className="text-right">Non-disabled</th>
            <th scope="col" className="text-right">95% CI</th>
            <th scope="col" className="text-right">Gap</th>
          </tr>
        </thead>
        <tbody>
          {seriesDates.map((date) => {
            const d = data.disabled.find((p) => p.date === date);
            const n = data.nonDisabled.find((p) => p.date === date);
            const gap = d && n ? Math.round((d.value - n.value) * factor) / factor : null;
            const ci = (p?: typeof d) =>
              p?.low != null && p?.high != null
                ? `${formatValue(indicator.unit, p.low)}–${formatValue(indicator.unit, p.high)}`
                : "–";
            return (
              <tr key={date}>
                <td>{date}</td>
                <td className="num">{formatValue(indicator.unit, d?.value)}</td>
                <td className="num">{ci(d)}</td>
                <td className="num">{formatValue(indicator.unit, n?.value)}</td>
                <td className="num">{ci(n)}</td>
                <td className="num">{formatGap(indicator.unit, gap)}</td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );

  return (
    <div className="grid lg:grid-cols-[260px_1fr] gap-6 items-start print:block">
      {/* filter rail */}
      <aside className="no-print bg-[#1f5f6b] text-white rounded-2xl p-5 space-y-4">
        <div className="flex items-center justify-between">
          <h2 className="text-[11px] uppercase tracking-[0.14em] text-[#cfe3e8]">Filters</h2>
          <button
            type="button"
            onClick={() => setF(defaults)}
            className="text-[11px] text-[#cfe3e8] underline underline-offset-2 hover:text-white"
          >
            Reset
          </button>
        </div>

        <fieldset>
          <legend className="text-[11px] uppercase tracking-[0.12em] text-[#cfe3e8] mb-1.5">
            Disability status
          </legend>
          <div className="space-y-1.5">
            {[
              { k: "showDisabled" as const, l: "Disabled" },
              { k: "showNonDisabled" as const, l: "Non-disabled" },
            ].map(({ k, l }) => (
              <label key={k} htmlFor={`f-${k}`} className="flex items-center gap-2 text-[13px] py-1.5 cursor-pointer">
                <input
                  id={`f-${k}`}
                  type="checkbox"
                  checked={f[k]}
                  onChange={(e) => set(k, e.target.checked)}
                  className="h-4 w-4 accent-white"
                />
                {l}
              </label>
            ))}
          </div>
        </fieldset>

        {select("Geography", f.geography, geos, (v) => set("geography", v))}
        {select("Age", f.age, indicator.ages, (v) => set("age", v))}
        {select("Ethnicity", f.ethnicity, indicator.ethnicities, (v) => set("ethnicity", v))}
        {select("Gender", f.gender, indicator.genders, (v) => set("gender", v))}
        {select("Standardisation", f.standardisation, indicator.standardisations, (v) => set("standardisation", v))}
        {select("Category", f.category, indicator.categories, (v) => set("category", v))}
        {select("Data collection period", f.collectionPeriod, indicator.collectionPeriods, (v) =>
          set("collectionPeriod", v),
        )}

        <p className="text-[11px] leading-relaxed text-[#bcd8de] pt-2 border-t border-[#3f7683]">
          {indicator.rows.toLocaleString()} published observations for this measure
          {geos.length > 1 ? ` across ${geos.length} geographies` : ""}
        </p>
      </aside>

      {/* chart card */}
      <div className="bg-surface border border-rule rounded-2xl p-5 print:border-0 print:p-0">
        <div className="flex flex-wrap items-start justify-between gap-3 mb-2">
          <div>
            <div className="flex flex-wrap items-center gap-2 mb-1.5">
              <span
                className={`inline-block rounded-full border px-2.5 py-0.5 text-[11px] font-medium ${
                  isExtended
                    ? "bg-[#e6f2f5] text-[#1f5f6b] border-[#b8dce3]"
                    : "bg-[#f3effa] text-brand border-[#dfd6f2]"
                }`}
              >
                {isExtended ? "Extended · Stats NZ API" : "Whaikaha baseline"}
              </span>
              {geos.length > 1 ? (
                <span className="inline-block rounded-full border border-[#a7f3d0] bg-[#ecfdf5] px-2.5 py-0.5 text-[11px] font-medium text-[#065f46]">
                  {f.geography}
                </span>
              ) : null}
            </div>
            <h2 className="font-serif text-brand text-xl leading-snug">{indicator.name}</h2>
            <p className="text-[12px] text-muted mt-1">
              {indicator.unit === "Percentage" ? "%" : indicator.unit} · {f.geography} · {f.age} ·{" "}
              {f.ethnicity} · {f.gender} · {f.standardisation}
              {indicator.categories.length > 1 ? ` · ${f.category}` : ""}
              {indicator.collectionPeriods.length > 1 ? ` · ${f.collectionPeriod}` : ""}
            </p>
          </div>
          <div className="no-print flex flex-wrap items-center gap-2">
            <div className="flex rounded-full border border-rule overflow-hidden">
              {[
                { v: false, l: "Show chart" },
                { v: true, l: "Show data table" },
              ].map((o) => (
                <button
                  type="button"
                  key={o.l}
                  onClick={() => setAsTable(o.v)}
                  aria-pressed={asTable === o.v}
                  className={`px-3.5 py-2 text-[12px] transition-colors ${
                    asTable === o.v ? "bg-brand text-white" : "bg-surface text-brand hover:bg-[#f3effa]"
                  }`}
                >
                  {o.l}
                </button>
              ))}
            </div>
            <button
              type="button"
              onClick={downloadCsv}
              disabled={!hasData}
              className="rounded-full border border-rule bg-surface px-3.5 py-2 text-[12px] text-brand hover:bg-[#f3effa] disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
            >
              Download CSV
            </button>
          </div>
        </div>

        {/* the same finding in words, so the chart is never the only route to the number */}
        {hasData && headline ? (
          <p className="text-[14px] text-foreground mb-2 max-w-2xl">
            In {headline.date}
            {f.geography !== "New Zealand" ? ` (${f.geography})` : ""},{" "}
            {headline.disabled != null && headline.nonDisabled != null ? (
              <>
                <strong className="font-medium">{formatValue(indicator.unit, headline.disabled)}</strong>{" "}
                {prep} disabled people compared with{" "}
                <strong className="font-medium">{formatValue(indicator.unit, headline.nonDisabled)}</strong>{" "}
                {prep} non-disabled people — a gap of{" "}
                <strong className="font-medium">{formatGap(indicator.unit, headline.gap)}</strong>.
              </>
            ) : headline.disabled != null ? (
              <>
                <strong className="font-medium">{formatValue(indicator.unit, headline.disabled)}</strong>{" "}
                {prep} disabled people (non-disabled comparison not shown).
              </>
            ) : (
              <>
                <strong className="font-medium">{formatValue(indicator.unit, headline.nonDisabled)}</strong>{" "}
                {prep} non-disabled people (disabled comparison not shown).
              </>
            )}
          </p>
        ) : null}

        <p aria-live="polite" className="sr-only">
          {hasData
            ? `Showing ${seriesDates.length} period${seriesDates.length === 1 ? "" : "s"} for ${f.geography}, ${f.age}, ${f.ethnicity}, ${f.gender}, ${f.standardisation}.`
            : "No published data for this combination of filters."}
        </p>

        {!hasData ? (
          <div className="py-16 text-center">
            <p className="text-[14px] text-foreground mb-1">No published data for this combination.</p>
            <p className="text-[12.5px] text-muted">
              Try a different geography, age, ethnicity or collection period, or reset the filters.
            </p>
          </div>
        ) : (
          <>
            {asTable ? (
              dataTable
            ) : (
              <Chart
                disabled={data.disabled}
                nonDisabled={data.nonDisabled}
                unit={indicator.unit}
                label={`${indicator.name} (${f.geography})`}
              />
            )}
            {/* Always include the data table when printing a chart view */}
            {!asTable ? <div className="hidden print:block mt-6">{dataTable}</div> : null}
          </>
        )}

        <p className="text-[11.5px] text-muted mt-3 leading-relaxed">
          {isExtended
            ? "Derived from full-enumeration Census / HLFS series via Stats NZ SDMX API (Total stated denominators; confidentialised cells suppressed). "
            : "Whiskers/bands show the published 95% confidence interval where available. "}
          Source: {indicator.sources.join("; ")}.
          {headline ? ` Latest period shown: ${headline.date}.` : ""}
        </p>
      </div>
    </div>
  );
}
