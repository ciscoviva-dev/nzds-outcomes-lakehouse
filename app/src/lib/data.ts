import catalogueRaw from "../data/indicators.json" with { type: "json" };
import manifestRaw from "../data/manifest.json" with { type: "json" };
import rowsRaw from "../data/rows.json" with { type: "json" };

export interface ExcludedIndicator {
  name: string;
  area: string;
  measureType: string;
  statuses: string[];
}

export interface SourceProvenance {
  name: string;
  baselineRows: number;
  extendedRows?: number;
  verification: string;
  adapterStatus: string;
  reconciliation: {
    upstreamRows: number;
    exactMatches: number;
    roundingDiffs: number;
    materialDrifts: number;
    upstreamOnly: number;
  } | null;
}

export interface PipelineManifest {
  generatedAt: string;
  engine: string;
  lakehouseUri?: string;
  mode: string;
  tableVersions?: Record<string, number>;
  summary?: {
    baselineIndicators: number;
    extendedIndicators: number;
    totalIndicators: number;
    baselineRows: number;
    extendedRows: number;
    totalRows: number;
    baselineSuppressed: number;
    extendedSuppressed: number;
    geographies: number;
  };
  sources: SourceProvenance[];
}

export interface Indicator {
  id: string;
  name: string;
  area: string;
  measureType: string;
  tier?: "baseline" | "extended";
  provenance?: string;
  unit: string;
  sources: string[];
  periods: number;
  rows: number;
  suppressed: number;
  geographies?: string[];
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
    geos?: string[];
  };
  rows: (number | null)[][];
}

// [indicator, date, age, eth, gender, status, value, low, high, std, cat, period, source, geo?]
export type Row = (number | null)[];

const catalogue = catalogueRaw as unknown as {
  indicators: Indicator[];
  excluded?: ExcludedIndicator[];
};
const file = rowsRaw as unknown as RowsFile;

export const indicators = catalogue.indicators;
export const excludedIndicators = catalogue.excluded ?? [];
export const manifest = manifestRaw as unknown as PipelineManifest;
export const dims = {
  ...file.dims,
  geos: file.dims.geos ?? ["New Zealand"],
};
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
  if (/hourly dollar/i.test(unit)) return `$${v.toFixed(2)}`;
  if (/dollar/i.test(unit)) return `$${Math.round(v).toLocaleString()}`;
  if (/days/i.test(unit)) return `${Math.round(v)} days`;
  return v.toFixed(1);
}

export function formatGap(unit: string, v: number | null | undefined): string {
  if (v == null) return "–";
  const sign = v > 0 ? "+" : v < 0 ? "−" : "";
  const abs = Math.abs(v);
  if (isPercent(unit)) return `${sign}${abs.toFixed(1)} pp`;
  if (/hourly dollar/i.test(unit)) return `${sign}$${abs.toFixed(2)}`;
  if (/dollar/i.test(unit)) return `${sign}$${Math.round(abs).toLocaleString()}`;
  if (/days/i.test(unit)) return `${sign}${Math.round(abs)} days`;
  return `${sign}${abs.toFixed(1)}`;
}

export interface Filter {
  geography: string;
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
  const { dates, ages, eths, genders, std, cats, periods, geos } = dims;

  for (const r of rows) {
    if (r[0] !== indicatorIndex) continue;
    const geoIdx = (r[13] as number | undefined) ?? 0;
    if ((geos[geoIdx] ?? "New Zealand") !== f.geography) continue;
    if (ages[r[2] as number] !== f.age) continue;
    if (eths[r[3] as number] !== f.ethnicity) continue;
    if (genders[r[4] as number] !== f.gender) continue;
    if (std[r[9] as number] !== f.standardisation) continue;
    if (cats[r[10] as number] !== f.category) continue;
    if (periods[r[11] as number] !== f.collectionPeriod) continue;

    const point: Point = {
      date: dates[r[1] as number],
      value: r[6] as number,
      low: r[7],
      high: r[8],
    };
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
  const { ages, eths, genders, std, cats, periods, geos } = dims;

  const cell = (r: Row, index: number) => (r[index] as number | undefined) ?? 0;

  const best = (index: number, fallback: string) => {
    const counts = new Map<string, number>();
    for (const r of mine) counts.set(String(cell(r, index)), (counts.get(String(cell(r, index))) ?? 0) + 1);
    return counts.size ? [...counts.entries()].sort((a, b) => b[1] - a[1])[0][0] : fallback;
  };

  const pick = (index: number, list: string[], preferred: string[]) => {
    const present = new Set(mine.map((r) => String(cell(r, index))));
    for (const p of preferred) if (present.has(String(list.indexOf(p)))) return p;
    const idx = Number(best(index, "0"));
    return list[idx] ?? list[0];
  };

  const candidate: Filter = {
    geography: pick(13, geos, ["New Zealand"]),
    age: pick(2, ages, ["15 years and over", "15-64 years", "All ages"]),
    ethnicity: pick(3, eths, ["All"]),
    gender: pick(4, genders, ["All"]),
    standardisation: pick(9, std, ["Age-standardised", "Non-standardised"]),
    category: pick(10, cats, ["At least one type of discrimination", "Any offence", "No category"]),
    collectionPeriod: pick(11, periods, ["1 year", "Census", "Quarter"]),
    showDisabled: true,
    showNonDisabled: true,
  };

  const check = slice(indicatorIndex, candidate);
  if (check.disabled.length > 0 || check.nonDisabled.length > 0) return candidate;

  // Fallback to the most frequent actual row combination (preferring New Zealand when available).
  const nzIdx = geos.indexOf("New Zealand");
  const pool = nzIdx >= 0 && mine.some((r) => cell(r, 13) === nzIdx) ? mine.filter((r) => cell(r, 13) === nzIdx) : mine;
  const comboCounts = new Map<string, number>();
  for (const r of pool) {
    const key = `${cell(r, 13)}|${cell(r, 2)}|${cell(r, 3)}|${cell(r, 4)}|${cell(r, 9)}|${cell(r, 10)}|${cell(r, 11)}`;
    comboCounts.set(key, (comboCounts.get(key) ?? 0) + 1);
  }
  const bestKey = [...comboCounts.entries()].sort((a, b) => b[1] - a[1])[0]?.[0];
  if (!bestKey) return candidate;
  const [goi, ai, ei, gi, si, ci, pi] = bestKey.split("|").map(Number);
  return {
    geography: geos[goi] ?? candidate.geography,
    age: ages[ai] ?? candidate.age,
    ethnicity: eths[ei] ?? candidate.ethnicity,
    gender: genders[gi] ?? candidate.gender,
    standardisation: std[si] ?? candidate.standardisation,
    category: cats[ci] ?? candidate.category,
    collectionPeriod: periods[pi] ?? candidate.collectionPeriod,
    showDisabled: true,
    showNonDisabled: true,
  };
}

function csvCell(v: string | number | null | undefined): string {
  if (v == null) return "";
  const s = String(v);
  return /[",\n\r]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s;
}

/** Build RFC-4180 CSV for the active filtered slice. */
export function buildCsv(
  indicator: Indicator,
  f: Filter,
  data: { disabled: Point[]; nonDisabled: Point[] },
): string {
  const dates = [...new Set([...data.disabled, ...data.nonDisabled].map((p) => p.date))];
  const decimals = /hourly dollar/i.test(indicator.unit) ? 2 : 1;
  const factor = 10 ** decimals;
  const lines = [
    ["Measure", indicator.name].map(csvCell).join(","),
    ["Provenance", indicator.tier === "extended" ? "Extended (Stats NZ SDMX API)" : "Whaikaha baseline"].map(csvCell).join(","),
    ["Geography", f.geography].map(csvCell).join(","),
    ["Unit", indicator.unit].map(csvCell).join(","),
    ["Filters", `${f.geography}; ${f.age}; ${f.ethnicity}; ${f.gender}; ${f.standardisation}; ${f.category}; ${f.collectionPeriod}`]
      .map(csvCell)
      .join(","),
    "",
    [
      "Date",
      "Geography",
      "Disabled",
      "Disabled 95% CI Low",
      "Disabled 95% CI High",
      "Non-disabled",
      "Non-disabled 95% CI Low",
      "Non-disabled 95% CI High",
      "Gap (Disabled - Non-disabled)",
    ].join(","),
  ];

  for (const date of dates) {
    const d = data.disabled.find((p) => p.date === date);
    const n = data.nonDisabled.find((p) => p.date === date);
    const gap = d && n ? (Math.round((d.value - n.value) * factor) / factor).toFixed(decimals) : "";
    lines.push(
      [
        date,
        f.geography,
        d?.value ?? "",
        d?.low ?? "",
        d?.high ?? "",
        n?.value ?? "",
        n?.low ?? "",
        n?.high ?? "",
        gap,
      ]
        .map(csvCell)
        .join(","),
    );
  }
  return lines.join("\r\n") + "\r\n";
}

/** Encode non-default filter and view state into a URL query string. */
export function filterToSearchParams(f: Filter, defaults: Filter, asTable: boolean): string {
  const p = new URLSearchParams();
  if (f.geography !== defaults.geography) p.set("geo", f.geography);
  if (f.age !== defaults.age) p.set("age", f.age);
  if (f.ethnicity !== defaults.ethnicity) p.set("eth", f.ethnicity);
  if (f.gender !== defaults.gender) p.set("gender", f.gender);
  if (f.standardisation !== defaults.standardisation) p.set("std", f.standardisation);
  if (f.category !== defaults.category) p.set("cat", f.category);
  if (f.collectionPeriod !== defaults.collectionPeriod) p.set("period", f.collectionPeriod);
  if (!f.showDisabled) p.set("dis", "0");
  if (!f.showNonDisabled) p.set("nondis", "0");
  if (asTable) p.set("view", "table");
  const qs = p.toString();
  return qs ? `?${qs}` : "";
}

/** Parse and validate URL query parameters against an indicator's allowed values. */
export function searchParamsToFilter(
  search: string,
  indicator: Indicator,
  defaults: Filter,
): { filter: Filter; asTable: boolean } {
  const p = new URLSearchParams(search);
  const valid = (key: string, allowed: string[], fallback: string) => {
    const v = p.get(key);
    return v && allowed.includes(v) ? v : fallback;
  };
  const geos = indicator.geographies ?? ["New Zealand"];
  return {
    filter: {
      geography: valid("geo", geos, defaults.geography),
      age: valid("age", indicator.ages, defaults.age),
      ethnicity: valid("eth", indicator.ethnicities, defaults.ethnicity),
      gender: valid("gender", indicator.genders, defaults.gender),
      standardisation: valid("std", indicator.standardisations, defaults.standardisation),
      category: valid("cat", indicator.categories, defaults.category),
      collectionPeriod: valid("period", indicator.collectionPeriods, defaults.collectionPeriod),
      showDisabled: p.get("dis") !== "0",
      showNonDisabled: p.get("nondis") !== "0",
    },
    asTable: p.get("view") === "table",
  };
}
