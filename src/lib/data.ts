import catalogueRaw from "@/data/indicators.json";
import rowsRaw from "@/data/rows.json";

export interface Indicator {
  id: string;
  name: string;
  area: string;
  measureType: string;
  unit: string;
  sources: string[];
  periods: number;
  rows: number;
  suppressed: number;
  ages: string[];
  ethnicities: string[];
  genders: string[];
  dates: string[];
  collectionPeriods: string[];
  standardisations: string[];
  categories: string[];
}

interface RowsFile {
  dims: {
    dates: string[];
    ages: string[];
    eths: string[];
    genders: string[];
    std: string[];
    cats: string[];
    periods: string[];
    sources: string[];
  };
  rows: number[][];
}

// [indicator, date, age, eth, gender, status, value, low, high, std, cat, period, source]
export type Row = number[];

const catalogue = catalogueRaw as unknown as { indicators: Indicator[] };
const file = rowsRaw as unknown as RowsFile;

export const indicators = catalogue.indicators;
export const dims = file.dims;
export const rows = file.rows;

export const byId = (id: string) => indicators.find((i) => i.id === id);
export const byNameIndex = (index: number) => indicators[index];

export const areas = [...new Set(indicators.map((i) => i.area))];

export const areaSlug = (a: string) =>
  a.toLowerCase().replace(/&/g, "and").replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");

export const areaFromSlug = (slug: string) => areas.find((a) => areaSlug(a) === slug);

export const isPercent = (unit: string) => /percentage/i.test(unit);

export function formatValue(unit: string, v: number | null | undefined): string {
  if (v == null) return "–";
  if (isPercent(unit)) return `${v.toFixed(1)}%`;
  if (/dollar/i.test(unit)) return `$${Math.round(v).toLocaleString()}`;
  if (/days/i.test(unit)) return `${Math.round(v)} days`;
  return v.toFixed(1);
}

export function formatGap(unit: string, v: number | null | undefined): string {
  if (v == null) return "–";
  const sign = v > 0 ? "+" : v < 0 ? "−" : "";
  const abs = Math.abs(v);
  if (isPercent(unit)) return `${sign}${abs.toFixed(1)} pp`;
  if (/dollar/i.test(unit)) return `${sign}$${Math.round(abs).toLocaleString()}`;
  if (/days/i.test(unit)) return `${sign}${Math.round(abs)} days`;
  return `${sign}${abs.toFixed(1)}`;
}

export interface Filter {
  age: string;
  ethnicity: string;
  gender: string;
  standardisation: string;
  category: string;
  collectionPeriod: string;
  showDisabled: boolean;
  showNonDisabled: boolean;
}

export interface Point {
  date: string;
  value: number;
  low: number | null;
  high: number | null;
}

/** Rows for one indicator, matching the chosen slice. */
export function slice(indicatorIndex: number, f: Filter): { disabled: Point[]; nonDisabled: Point[] } {
  const d: Point[] = [];
  const n: Point[] = [];
  const { dates, ages, eths, genders, std, cats, periods } = dims;

  for (const r of rows) {
    if (r[0] !== indicatorIndex) continue;
    if (ages[r[2]] !== f.age) continue;
    if (eths[r[3]] !== f.ethnicity) continue;
    if (genders[r[4]] !== f.gender) continue;
    if (std[r[9]] !== f.standardisation) continue;
    if (cats[r[10]] !== f.category) continue;
    if (periods[r[11]] !== f.collectionPeriod) continue;

    const point: Point = { date: dates[r[1]], value: r[6], low: r[7], high: r[8] };
    if (r[5] === 1) {
      if (f.showDisabled) d.push(point);
    } else if (f.showNonDisabled) n.push(point);
  }

  const order = (p: Point) => dates.indexOf(p.date);
  return { disabled: d.sort((a, b) => order(a) - order(b)), nonDisabled: n.sort((a, b) => order(a) - order(b)) };
}

/** Sensible starting filter: the slice with the most complete data. */
export function defaultFilter(indicatorIndex: number): Filter {
  const mine = rows.filter((r) => r[0] === indicatorIndex);
  const { ages, eths, genders, std, cats, periods } = dims;

  const best = (index: number, fallback: string) => {
    const counts = new Map<string, number>();
    for (const r of mine) counts.set(String(r[index]), (counts.get(String(r[index])) ?? 0) + 1);
    return counts.size ? [...counts.entries()].sort((a, b) => b[1] - a[1])[0][0] : fallback;
  };

  const pick = (index: number, list: string[], preferred: string[]) => {
    const present = new Set(mine.map((r) => String(r[index])));
    for (const p of preferred) if (present.has(String(list.indexOf(p)))) return p;
    const idx = Number(best(index, "0"));
    return list[idx] ?? list[0];
  };

  return {
    // the published dashboard defaults to the whole adult population
    age: pick(2, ages, ["15 years and over", "15-64 years"]),
    ethnicity: pick(3, eths, ["All"]),
    gender: pick(4, genders, ["All"]),
    standardisation: pick(9, std, ["Age-standardised", "Non-standardised"]),
    category: pick(10, cats, ["At least one type of discrimination", "Any offence", "No category"]),
    collectionPeriod: pick(11, periods, ["1 year", "Quarter"]),
    showDisabled: true,
    showNonDisabled: true,
  };
}
