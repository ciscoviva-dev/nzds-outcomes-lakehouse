"use client";

import { useState } from "react";
import { formatValue, isPercent, type Point } from "@/lib/data";

// Both series meet WCAG 2.2 SC 1.4.11 (non-text contrast >= 3:1 on white):
// #1f5f6b = 7.2:1, #568c9a = 3.7:1. They also differ in lightness (1.9:1 apart),
// so the pair stays distinguishable in greyscale and for colour vision deficiency.
const DARK = "#1f5f6b";
const LIGHT = "#568c9a";

const range = (points: Point[]) =>
  points.length
    ? `${Math.min(...points.map((p) => p.value)).toFixed(1)}–${Math.max(...points.map((p) => p.value)).toFixed(1)}`
    : "no data";

/** Split a series into contiguous runs so missing/suppressed dates break the line. */
function contiguousRuns(points: Point[], dates: string[]): Point[][] {
  if (!points.length) return [];
  const runs: Point[][] = [[points[0]]];
  for (let i = 1; i < points.length; i++) {
    const prevIdx = dates.indexOf(points[i - 1].date);
    const currIdx = dates.indexOf(points[i].date);
    if (currIdx - prevIdx === 1) {
      runs[runs.length - 1].push(points[i]);
    } else {
      runs.push([points[i]]);
    }
  }
  return runs;
}

export default function Chart({
  disabled,
  nonDisabled,
  unit,
  label,
}: {
  disabled: Point[];
  nonDisabled: Point[];
  unit: string;
  label: string;
}) {
  const [active, setActive] = useState<{ series: "Disabled" | "Non-disabled"; p: Point } | null>(null);

  const dates = [
    ...new Set([...disabled.map((d) => d.date), ...nonDisabled.map((d) => d.date)]),
  ];
  const asLine = dates.length > 8;
  const percent = isPercent(unit);

  const W = 880, H = 430;
  const M = { top: 34, right: 18, bottom: 58, left: 62 };
  const iw = W - M.left - M.right;
  const ih = H - M.top - M.bottom;

  const allValues = [...disabled, ...nonDisabled].flatMap((p) => [p.value, p.high ?? p.value]);
  const maxV = percent ? 100 : Math.max(...allValues, 1) * 1.12;

  const y = (v: number) => M.top + ih - (v / maxV) * ih;
  const band = iw / Math.max(dates.length, 1);
  const barW = Math.min(38, band * 0.3);
  const ticks = percent ? [0, 20, 40, 60, 80, 100] : [0, 0.25, 0.5, 0.75, 1].map((t) => Math.round(t * maxV));
  const at = (arr: Point[], i: number) => arr.find((p) => p.date === dates[i]);
  const cx = (i: number) => M.left + band * i + band / 2;
  const labelEvery = dates.length > 6 ? 2 : 1;

  const formatCi = (p: Point) =>
    p.low != null && p.high != null
      ? `95% CI ${formatValue(unit, p.low)}–${formatValue(unit, p.high)}`
      : "95% CI not published";

  // A summary a screen reader can use without reading the table: direction and range.
  const summary = [
    `Chart: ${label}.`,
    `${dates.length} period${dates.length === 1 ? "" : "s"}, ${dates[0] ?? ""}${dates.length > 1 ? ` to ${dates[dates.length - 1]}` : ""}.`,
    disabled.length ? `Disabled ${range(disabled)}${percent ? "%" : ""}.` : "No disabled data.",
    nonDisabled.length ? `Non-disabled ${range(nonDisabled)}${percent ? "%" : ""}.` : "No non-disabled data.",
  ].join(" ");

  return (
    <figure className="m-0">
      <figcaption className="sr-only">{summary}</figcaption>

      <div className="flex flex-wrap items-center justify-end gap-5 text-[12px] text-muted mb-2">
        <span className="flex items-center gap-2">
          <span className="w-3 h-3 rounded-sm" style={{ background: DARK }} aria-hidden /> Disabled
          <span className="sr-only">, darker and </span>
          <span aria-hidden className="text-[11px]">{asLine ? "solid line" : "left bar"}</span>
        </span>
        <span className="flex items-center gap-2">
          <span className="w-3 h-3 rounded-sm" style={{ background: LIGHT }} aria-hidden /> Non-disabled
          <span className="sr-only">, lighter and </span>
          <span aria-hidden className="text-[11px]">{asLine ? "lighter line" : "right bar"}</span>
        </span>
      </div>

      <svg
        viewBox={`0 0 ${W} ${H}`}
        width="100%"
        role="img"
        aria-label={summary}
        style={{ height: "auto" }}
      >
        {ticks.map((t) => (
          <g key={t}>
            <line x1={M.left} x2={W - M.right} y1={y(t)} y2={y(t)} stroke="#e6e3d6" strokeWidth="1" />
            <text x={M.left - 10} y={y(t) + 4} textAnchor="end" fontSize="12" fill="#4b5563">
              {percent ? `${Math.round(t)}%` : Math.round(t).toLocaleString()}
            </text>
          </g>
        ))}

        {asLine ? (
          <>
            {[
              { name: "Non-disabled" as const, points: nonDisabled, color: LIGHT, width: 2 },
              { name: "Disabled" as const, points: disabled, color: DARK, width: 2.5 },
            ].map(({ name, points, color, width }) =>
              contiguousRuns(points, dates).map((run, ri) => {
                const ciPts = run.filter((p) => p.low != null && p.high != null);
                const poly =
                  ciPts.length >= 2
                    ? [
                        ...ciPts.map((p) => `${cx(dates.indexOf(p.date))},${y(p.high!)}`),
                        ...ciPts
                          .slice()
                          .reverse()
                          .map((p) => `${cx(dates.indexOf(p.date))},${y(p.low!)}`),
                      ].join(" ")
                    : null;

                return (
                  <g key={`${name}-${ri}`}>
                    {poly ? <polygon points={poly} fill={color} fillOpacity="0.14" stroke="none" /> : null}
                    {run.length > 1 ? (
                      <polyline
                        fill="none"
                        stroke={color}
                        strokeWidth={width}
                        points={run.map((p) => `${cx(dates.indexOf(p.date))},${y(p.value)}`).join(" ")}
                      />
                    ) : null}
                    {run.map((p) => {
                      const px = cx(dates.indexOf(p.date));
                      const py = y(p.value);
                      const isActive = active?.series === name && active.p.date === p.date;
                      return (
                        <g key={`${name}-${p.date}`}>
                          {run.length === 1 && p.low != null && p.high != null ? (
                            <line x1={px} x2={px} y1={y(p.low)} y2={y(p.high)} stroke={color} strokeWidth="1.5" />
                          ) : null}
                          {isActive && p.low != null && p.high != null ? (
                            <line x1={px} x2={px} y1={y(p.low)} y2={y(p.high)} stroke="#374151" strokeWidth="1.5" />
                          ) : null}
                          <circle
                            cx={px}
                            cy={py}
                            r={isActive ? 5.5 : 3.2}
                            fill={color}
                            stroke={isActive ? "#1e1c20" : "none"}
                            strokeWidth={isActive ? 1.5 : 0}
                          />
                          <circle
                            cx={px}
                            cy={py}
                            r={12}
                            fill="transparent"
                            tabIndex={0}
                            role="button"
                            aria-label={`${name}, ${p.date}: ${formatValue(unit, p.value)}, ${formatCi(p)}`}
                            className="cursor-pointer outline-none"
                            onMouseEnter={() => setActive({ series: name, p })}
                            onMouseLeave={() => setActive((cur) => (cur?.p.date === p.date && cur.series === name ? null : cur))}
                            onFocus={() => setActive({ series: name, p })}
                            onBlur={() => setActive((cur) => (cur?.p.date === p.date && cur.series === name ? null : cur))}
                          >
                            <title>{`${name} · ${p.date}: ${formatValue(unit, p.value)} (${formatCi(p)})`}</title>
                          </circle>
                        </g>
                      );
                    })}
                  </g>
                );
              }),
            )}
          </>
        ) : (
          dates.map((date, i) => {
            const d = at(disabled, i);
            const n = at(nonDisabled, i);
            return (
              <g key={date}>
                {[
                  { name: "Disabled" as const, p: d, x: cx(i) - barW - 1.5, fill: DARK },
                  { name: "Non-disabled" as const, p: n, x: cx(i) + 1.5, fill: LIGHT },
                ].map(({ name, p, x, fill }) => {
                  if (!p) return null;
                  const isActive = active?.series === name && active.p.date === p.date;
                  return (
                    <g key={name}>
                      <rect
                        x={x}
                        y={y(p.value)}
                        width={barW}
                        height={Math.max(y(0) - y(p.value), 1)}
                        fill={fill}
                        stroke={isActive ? "#1e1c20" : "none"}
                        strokeWidth={isActive ? 2 : 0}
                        tabIndex={0}
                        role="button"
                        aria-label={`${name}, ${p.date}: ${formatValue(unit, p.value)}, ${formatCi(p)}`}
                        className="cursor-pointer outline-none"
                        onMouseEnter={() => setActive({ series: name, p })}
                        onMouseLeave={() => setActive((cur) => (cur?.p.date === p.date && cur.series === name ? null : cur))}
                        onFocus={() => setActive({ series: name, p })}
                        onBlur={() => setActive((cur) => (cur?.p.date === p.date && cur.series === name ? null : cur))}
                      >
                        <title>{`${name} · ${p.date}: ${formatValue(unit, p.value)} (${formatCi(p)})`}</title>
                      </rect>
                      {p.low != null && p.high != null ? (
                        <g stroke="#374151" strokeWidth="1" className="pointer-events-none">
                          <line x1={x + barW / 2} x2={x + barW / 2} y1={y(p.low)} y2={y(p.high)} />
                          <line x1={x + barW / 2 - 4} x2={x + barW / 2 + 4} y1={y(p.high)} y2={y(p.high)} />
                          <line x1={x + barW / 2 - 4} x2={x + barW / 2 + 4} y1={y(p.low)} y2={y(p.low)} />
                        </g>
                      ) : null}
                      {dates.length <= 6 ? (
                        <text
                          x={x + barW / 2}
                          y={y(p.value) - 8}
                          textAnchor="middle"
                          fontSize="11"
                          fill="#1e1c20"
                          fontWeight="600"
                          className="pointer-events-none"
                        >
                          {formatValue(unit, p.value)}
                        </text>
                      ) : null}
                    </g>
                  );
                })}
              </g>
            );
          })
        )}

        <line x1={M.left} x2={W - M.right} y1={y(0)} y2={y(0)} stroke="#6b7280" />

        {dates.map((date, i) =>
          i % labelEvery === 0 || i === dates.length - 1 ? (
            <text key={date} x={cx(i)} y={H - 26} textAnchor="middle" fontSize="12" fill="#374151">
              {date}
            </text>
          ) : null,
        )}

        <text x={M.left + iw / 2} y={H - 6} textAnchor="middle" fontSize="12" fill="#4b5563">
          Date
        </text>
      </svg>

      <div
        aria-live="polite"
        className="mt-2 min-h-[28px] rounded-lg bg-[#f8f6ec] px-3 py-1.5 text-[12.5px] text-foreground flex flex-wrap items-center justify-between gap-2"
      >
        {active ? (
          <span>
            <strong className="font-medium">{active.series}</strong> · {active.p.date}:{" "}
            <strong className="font-medium">{formatValue(unit, active.p.value)}</strong>{" "}
            <span className="text-muted">({formatCi(active.p)})</span>
          </span>
        ) : (
          <span className="text-muted">
            Hover or focus any {asLine ? "point" : "bar"} to inspect its exact value and 95% CI.
          </span>
        )}
      </div>
    </figure>
  );
}
