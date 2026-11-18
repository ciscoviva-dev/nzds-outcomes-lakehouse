import raw from "@/data/indicators.json";

export type Unit = "Percentage" | "Median dollars" | "Days" | "Average (mean)" | string;

export interface Cut {
  label: string;
  disabled: number;
  nonDisabled: number;
  gap: number;
}

export interface SeriesPoint {
  period: string;
  disabled: number;
  nonDisabled: number;
}

export interface Indicator {
  id: string;
  name: string;
  area: string;
  measureType: string;
  unit: Unit;
  sources: string[];
  periods: number;
  rows: number;
  suppressed: number;
  comparable: boolean;

  source?: string;
  period?: string;
  cohort?: string;
  standardisation?: string;
  category?: string;
  disabled?: number;
  nonDisabled?: number;
  gap?: number;
  ciDisabled?: [number | null, number | null];
  ciNonDisabled?: [number | null, number | null];
  series?: SeriesPoint[];
  cuts?: { age: Cut[]; gender: Cut[]; ethnicity: Cut[] };
}

export const data = raw as unknown as {
  meta: {
    source: string;
    rows: number;
    indicators: number;
    comparable: number;
    sources: number;
    suppressedCells: number;
    areas: string[];
  };
  indicators: Indicator[];
};

export const comparable = data.indicators
  .filter((i) => i.comparable)
  .sort((a, b) => Math.abs(b.gap ?? 0) - Math.abs(a.gap ?? 0));

export const byId = (id: string) => data.indicators.find((i) => i.id === id);

const isPercent = (unit: Unit) => /percentage/i.test(unit);

export function formatValue(unit: Unit, v: number | undefined): string {
  if (v == null) return "–";
  if (isPercent(unit)) return `${v.toFixed(1)}%`;
  if (/dollar/i.test(unit)) return `$${Math.round(v).toLocaleString()}`;
  if (/days/i.test(unit)) return `${Math.round(v)} days`;
  return v.toFixed(1);
}

export function formatGap(unit: Unit, v: number | undefined): string {
  if (v == null) return "–";
  const sign = v > 0 ? "+" : v < 0 ? "−" : "";
  const abs = Math.abs(v);
  if (isPercent(unit)) return `${sign}${abs.toFixed(1)} pp`;
  if (/dollar/i.test(unit)) return `${sign}$${Math.round(abs).toLocaleString()}`;
  if (/days/i.test(unit)) return `${sign}${Math.round(abs)} days`;
  return `${sign}${abs.toFixed(1)}`;
}

/** Share of the widest value in the pair — for drawing proportional bars. */
export function barFraction(unit: Unit, values: (number | undefined)[]): number {
  const max = Math.max(...values.filter((v): v is number => v != null), 1);
  return isPercent(unit) ? 100 : max;
}

export const shortArea = (a: string) => (a === "Employment and education" ? "Employment & education" : a);
