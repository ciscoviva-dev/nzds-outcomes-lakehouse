"use client";

import { useMemo, useState } from "react";
import Chart from "./Chart";
import {
  defaultFilter,
  formatGap,
  formatValue,
  rows as allRows,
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
  const [f, setF] = useState<Filter>(() => defaultFilter(index));
  const [asTable, setAsTable] = useState(false);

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
      gap: d && n ? Math.round((d.value - n.value) * 10) / 10 : null,
    };
  }, [data, seriesDates]);

  const set = <K extends keyof Filter>(k: K, v: Filter[K]) => setF((prev) => ({ ...prev, [k]: v }));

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

  return (
    <div className="grid lg:grid-cols-[260px_1fr] gap-6 items-start">
      {/* filter rail */}
      <aside className="bg-[#1f5f6b] text-white rounded-2xl p-5 space-y-4">
        <div className="flex items-center justify-between">
          <h2 className="text-[11px] uppercase tracking-[0.14em] text-[#cfe3e8]">Filters</h2>
          <button
            onClick={() => setF(defaultFilter(index))}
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

        {select("Age", f.age, indicator.ages, (v) => set("age", v))}
        {select("Ethnicity", f.ethnicity, indicator.ethnicities, (v) => set("ethnicity", v))}
        {select("Gender", f.gender, indicator.genders, (v) => set("gender", v))}
        {select("Standardisation", f.standardisation, indicator.standardisations, (v) => set("standardisation", v))}
        {select("Category", f.category, indicator.categories, (v) => set("category", v))}
        {select("Data collection period", f.collectionPeriod, indicator.collectionPeriods, (v) =>
          set("collectionPeriod", v),
        )}

        <p className="text-[11px] leading-relaxed text-[#bcd8de] pt-2 border-t border-[#3f7683]">
          {allRows.filter((r) => r[0] === index).length.toLocaleString()} published observations for
          this measure
        </p>
      </aside>

      {/* chart card */}
      <div className="bg-surface border border-rule rounded-2xl p-5">
        <div className="flex flex-wrap items-start justify-between gap-3 mb-2">
          <div>
            <h2 className="font-serif text-brand text-xl leading-snug">{indicator.name}</h2>
            <p className="text-[12px] text-muted mt-1">
              {indicator.unit === "Percentage" ? "%" : indicator.unit} · {f.age} · {f.ethnicity} ·{" "}
              {f.gender} · {f.standardisation}
            </p>
          </div>
          <div className="flex rounded-full border border-rule overflow-hidden">
            {[
              { v: false, l: "Show chart" },
              { v: true, l: "Show data table" },
            ].map((o) => (
              <button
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
        </div>

        {/* the same finding in words, so the chart is never the only route to the number */}
        {hasData && headline ? (
          <p className="text-[14px] text-foreground mb-2 max-w-2xl">
            In {headline.date}, <strong className="font-medium">
              {formatValue(indicator.unit, headline.disabled)}
            </strong>{" "}
            of disabled people against{" "}
            <strong className="font-medium">{formatValue(indicator.unit, headline.nonDisabled)}</strong>{" "}
            of non-disabled people
            {headline.gap != null ? (
              <>
                {" "}— a difference of{" "}
                <strong className="font-medium">{formatGap(indicator.unit, headline.gap)}</strong>.
              </>
            ) : (
              "."
            )}
          </p>
        ) : null}

        <p aria-live="polite" className="sr-only">
          {hasData
            ? `Showing ${seriesDates.length} period${seriesDates.length === 1 ? "" : "s"} for ${f.age}, ${f.ethnicity}, ${f.gender}, ${f.standardisation}.`
            : "No published data for this combination of filters."}
        </p>

        {!hasData ? (
          <div className="py-16 text-center">
            <p className="text-[14px] text-foreground mb-1">No published data for this combination.</p>
            <p className="text-[12.5px] text-muted">
              Try a different age, ethnicity or collection period, or reset the filters.
            </p>
          </div>
        ) : asTable ? (
          <div className="overflow-x-auto mt-4">
            <table className="data">
              <caption className="sr-only">
                {indicator.name}: disabled and non-disabled values with 95% confidence bounds
              </caption>
              <thead>
                <tr>
                  <th scope="col">Date</th>
                  <th scope="col" className="text-right">Disabled</th>
                  <th scope="col" className="text-right">95% CI</th>
                  <th scope="col" className="text-right">Non-disabled</th>
                  <th scope="col" className="text-right">95% CI</th>
                </tr>
              </thead>
              <tbody>
                {[...new Set([...data.disabled, ...data.nonDisabled].map((p) => p.date))].map((date) => {
                  const d = data.disabled.find((p) => p.date === date);
                  const n = data.nonDisabled.find((p) => p.date === date);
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
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        ) : (
          <Chart
            disabled={data.disabled}
            nonDisabled={data.nonDisabled}
            unit={indicator.unit}
            label={indicator.name}
          />
        )}

        <p className="text-[11.5px] text-muted mt-3 leading-relaxed">
          Whiskers show the published 95% confidence interval where available. Source:{" "}
          {indicator.sources.join("; ")}.
          {headline ? ` Latest period shown: ${headline.date}.` : ""}
        </p>
      </div>
    </div>
  );
}
