import { formatValue, type SeriesPoint, type Unit } from "@/lib/data";

/** Simple, dependency-free line chart with an accessible data table. */
export default function Trend({
  points,
  unit,
  label,
}: {
  points: SeriesPoint[];
  unit: Unit;
  label: string;
}) {
  const W = 760, H = 260;
  const M = { top: 16, right: 16, bottom: 34, left: 48 };
  const iw = W - M.left - M.right;
  const ih = H - M.top - M.bottom;

  const percent = /percentage/i.test(unit);
  const maxV = percent ? 100 : Math.max(...points.flatMap((p) => [p.disabled, p.nonDisabled])) * 1.1;
  const x = (i: number) => M.left + (points.length === 1 ? iw / 2 : (i / (points.length - 1)) * iw);
  const y = (v: number) => M.top + ih - (v / maxV) * ih;

  const path = (key: "disabled" | "nonDisabled") =>
    points.map((p, i) => `${i === 0 ? "M" : "L"}${x(i).toFixed(1)},${y(p[key]).toFixed(1)}`).join(" ");

  const ticks = [0, 0.25, 0.5, 0.75, 1].map((t) => t * maxV);
  const step = Math.ceil(points.length / 6);

  return (
    <div className="bg-surface border border-rule rounded-2xl p-5">
      <div className="flex flex-wrap items-center justify-between gap-3 mb-3">
        <h3 className="font-serif text-brand text-lg">Trend</h3>
        <div className="flex items-center gap-5 text-[12px] text-muted">
          <span className="flex items-center gap-2">
            <span className="w-3 h-[3px] rounded bg-brand" /> disabled
          </span>
          <span className="flex items-center gap-2">
            <span className="w-3 h-[3px] rounded bg-[#9ca3af]" /> non-disabled
          </span>
        </div>
      </div>

      <svg
        viewBox={`0 0 ${W} ${H}`}
        width="100%"
        role="img"
        aria-label={`Trend for ${label}: disabled and non-disabled rates over ${points.length} periods`}
        style={{ height: "auto" }}
      >
        {ticks.map((t, i) => (
          <g key={i}>
            <line x1={M.left} x2={W - M.right} y1={y(t)} y2={y(t)} stroke="#eeeade" strokeWidth="1" />
            <text x={M.left - 8} y={y(t) + 4} textAnchor="end" fontSize="11" fill="#6b7280">
              {percent ? `${Math.round(t)}%` : Math.round(t)}
            </text>
          </g>
        ))}

        <polyline fill="none" stroke="#9ca3af" strokeWidth="2" points={points.map((p, i) => `${x(i)},${y(p.nonDisabled)}`).join(" ")} />
        <polyline fill="none" stroke="#493276" strokeWidth="2.5" points={points.map((p, i) => `${x(i)},${y(p.disabled)}`).join(" ")} />

        {points.map((p, i) => (
          <g key={p.period}>
            <circle cx={x(i)} cy={y(p.nonDisabled)} r="3" fill="#9ca3af" />
            <circle cx={x(i)} cy={y(p.disabled)} r="3.2" fill="#493276" />
            {i % step === 0 || i === points.length - 1 ? (
              <text x={x(i)} y={H - 12} textAnchor="middle" fontSize="10.5" fill="#6b7280">
                {p.period}
              </text>
            ) : null}
          </g>
        ))}
      </svg>

      <details className="mt-3">
        <summary className="cursor-pointer text-[12px] text-muted hover:text-brand transition-colors select-none">
          View trend as a table
        </summary>
        <table className="data mt-3">
          <caption className="sr-only">{label} — disabled and non-disabled rates by period</caption>
          <thead>
            <tr>
              <th scope="col">Period</th>
              <th scope="col" className="text-right">Disabled</th>
              <th scope="col" className="text-right">Non-disabled</th>
            </tr>
          </thead>
          <tbody>
            {points.map((p) => (
              <tr key={p.period}>
                <td>{p.period}</td>
                <td className="num">{formatValue(unit, p.disabled)}</td>
                <td className="num">{formatValue(unit, p.nonDisabled)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </details>
    </div>
  );
}
