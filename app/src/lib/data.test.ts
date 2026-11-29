import assert from "node:assert/strict";
import test from "node:test";
import {
  buildCsv,
  defaultFilter,
  dims,
  excludedIndicators,
  filterToSearchParams,
  formatGap,
  formatValue,
  indicators,
  manifest,
  searchParamsToFilter,
  slice,
} from "./data.ts";

test("all 61 baseline and extended indicators resolve a non-empty default slice", () => {
  const baseline = indicators.filter((i) => i.tier !== "extended");
  const extended = indicators.filter((i) => i.tier === "extended");
  assert.equal(baseline.length, 45);
  assert.equal(extended.length, 16);
  assert.equal(excludedIndicators.length, 5);
  assert.equal(dims.geos.length, 21);
  assert.equal(dims.geos[0], "New Zealand");

  for (let i = 0; i < indicators.length; i++) {
    const f = defaultFilter(i);
    assert.equal(f.geography, "New Zealand");
    const data = slice(i, f);
    assert.ok(
      data.disabled.length > 0 || data.nonDisabled.length > 0,
      `Expected non-empty default slice for ${indicators[i].id}`,
    );
  }
});

test("baseline suppressed count equals 109 and manifest records Delta Lakehouse versions", () => {
  const baselineSuppressed = indicators
    .filter((i) => i.tier !== "extended")
    .reduce((sum, ind) => sum + ind.suppressed, 0);
  assert.equal(baselineSuppressed, 109);
  assert.equal(manifest.engine, "python-deltalake");
  assert.ok(manifest.tableVersions && "gold/outcomes_mart" in manifest.tableVersions);
});

test("formatValue and formatGap handle Percentage, Median dollars, Hourly dollars, and Average (mean)", () => {
  assert.equal(formatValue("Percentage", 57.9), "57.9%");
  assert.equal(formatValue("Median dollars", 1200), "$1,200");
  assert.equal(formatValue("Hourly dollars", 28.5), "$28.50");
  assert.equal(formatValue("Average (mean)", 7.4), "7.4");
  assert.equal(formatValue("Percentage", null), "–");

  assert.equal(formatGap("Percentage", -30), "−30.0 pp");
  assert.equal(formatGap("Hourly dollars", -3.25), "−$3.25");
  assert.equal(formatGap("Median dollars", -192), "−$192");
});

test("URL search params round-trip including regional Geography and reject invalid options", () => {
  const regIdx = indicators.findIndex((i) => (i.geographies?.length ?? 1) > 1);
  assert.ok(regIdx >= 0, "Expected at least one regional indicator");
  const ind = indicators[regIdx];
  const def = defaultFilter(regIdx);

  assert.equal(filterToSearchParams(def, def, false), "");

  const modified = { ...def, geography: "Auckland Region", showDisabled: false };
  const qs = filterToSearchParams(modified, def, true);
  assert.match(qs, /geo=Auckland\+Region/);
  assert.match(qs, /dis=0/);
  assert.match(qs, /view=table/);

  const parsed = searchParamsToFilter(qs, ind, def);
  assert.equal(parsed.filter.geography, "Auckland Region");
  assert.equal(parsed.filter.showDisabled, false);
  assert.equal(parsed.asTable, true);

  const invalid = searchParamsToFilter("?geo=Atlantis&age=NotARealAge", ind, def);
  assert.equal(invalid.filter.geography, def.geography);
  assert.equal(invalid.filter.age, def.age);
});

test("buildCsv outputs Provenance, Geography, columns, and gap", () => {
  const regIdx = indicators.findIndex((i) => (i.geographies?.length ?? 1) > 1);
  const ind = indicators[regIdx];
  const f = { ...defaultFilter(regIdx), geography: "Wellington Region" };
  const data = slice(regIdx, f);
  const csv = buildCsv(ind, f, data);
  const lines = csv.trim().split("\r\n");
  assert.ok(lines[0].startsWith("Measure,"));
  assert.ok(lines[1].startsWith("Provenance,Extended"));
  assert.equal(lines[2], "Geography,Wellington Region");
  assert.ok(lines[6].startsWith("Date,Geography,Disabled,Disabled 95% CI Low"));
  assert.ok(lines.length > 7);
});
