import { formatGap, formatValue, type Cut, type Unit } from "@/lib/data";

const TITLES: Record<string, string> = {
  age: "By age group",
  gender: "By gender",
  ethnicity: "By ethnicity",
};

export default function Cuts({
  cuts,
  unit,
  period,
}: {
  cuts: { age: Cut[]; gender: Cut[]; ethnicity: Cut[] };
  unit: Unit;
  period: string;
}) {
  const dims = (["age", "gender", "ethnicity"] as const).filter((d) => cuts[d]?.length > 0);
  if (!dims.length) {
    return (
      <p className="text-[13px] text-muted">
        This source publishes no breakdowns by age, gender or ethnicity for this indicator.
      </p>
    );
  }

  return (
    <div className="space-y-6">
      <p className="text-[13px] text-muted">
        Same source, period ({period}) and standardisation as the headline. Suppressed cells are
        omitted, so some groups may be missing.
      </p>
      <div className="grid md:grid-cols-3 gap-6">
        {dims.map((dim) => (
          <div key={dim} className="bg-surface border border-rule rounded-xl p-4">
            <h3 className="font-serif text-brand text-base mb-3">{TITLES[dim]}</h3>
            <table className="data">
              <thead>
                <tr>
                  <th scope="col">Group</th>
                  <th scope="col" className="text-right">Disabled</th>
                  <th scope="col" className="text-right">Gap</th>
                </tr>
              </thead>
              <tbody>
                {cuts[dim].map((c) => (
                  <tr key={c.label}>
                    <td>{c.label}</td>
                    <td className="num">{formatValue(unit, c.disabled)}</td>
                    <td className="num">{formatGap(unit, c.gap)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ))}
      </div>
    </div>
  );
}
