"""Emits two datasets for the dashboard:

  indicators.json  catalogue + headline comparison per indicator (used by lists)
  rows.json        every disabled / non-disabled observation, index-encoded, so the
                   client can filter by age, ethnicity, gender, date and period

Index encoding keeps the row file small (a few hundred KB) while making real
filtering possible without a backend.
"""

import hashlib
import json
import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
CSV = ROOT.parent / "NZDS-2026-2030-outcomes-monitoring-dashboard-data.csv"
DATA = ROOT / "src" / "data"
DATA.mkdir(parents=True, exist_ok=True)

df = pd.read_csv(CSV, dtype=str, keep_default_na=False)
df["Source"] = df.Source.str.strip()
df["val"] = pd.to_numeric(df.Indicator_value, errors="coerce")
df["low"] = pd.to_numeric(df.Indicator_value_low, errors="coerce")
df["high"] = pd.to_numeric(df.Indicator_value_high, errors="coerce")
df = df[df.Disability_status.isin(["Disabled", "Non-disabled"]) & df.val.notna()].copy()

AGE_PREFERENCE = ["15-64 years", "15 years and over"]


def slug(text: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    if len(s) <= 70:
        return s
    return f"{s[:63].rstrip('-')}-{hashlib.sha1(text.encode()).hexdigest()[:6]}"


def date_key(d: str):
    m = re.match(r"(\d{4})(?:\s*Q([1-4]))?", d or "")
    return (int(m.group(1)), int(m.group(2) or 4)) if m else (0, 0)


# ------------------------------------------------------------------ catalogue
records = []
for indicator, rows in df.groupby("Indicator"):
    area = rows.Outcome_area.mode().iloc[0]
    records.append({
        "id": slug(indicator),
        "name": indicator,
        "area": area,
        "measureType": rows.Measure_type.mode().iloc[0],
        "unit": rows.Indicator_units.mode().iloc[0],
        "sources": sorted(rows.Source.unique()),
        "periods": int(rows.Date.nunique()),
        "rows": int(len(rows)),
        "suppressed": int((rows.Suppression.str.strip() == "S").sum()),
        "ages": sorted(rows.Age.unique()),
        "ethnicities": sorted(rows.Ethnicity.unique()),
        "genders": sorted(rows.Gender.unique()),
        "dates": sorted(rows.Date.unique(), key=date_key),
        "collectionPeriods": sorted(rows.Data_collection_period.unique()),
        "standardisations": sorted(rows.Standardisation.unique()),
        "categories": sorted(rows.Category.unique()),
    })

records.sort(key=lambda r: (r["area"], r["measureType"] != "Primary", r["name"]))

# ------------------------------------------------------------------ rows
DIMS = {
    "dates": sorted(df.Date.unique(), key=date_key),
    "ages": sorted(df.Age.unique()),
    "eths": sorted(df.Ethnicity.unique()),
    "genders": sorted(df.Gender.unique()),
    "std": sorted(df.Standardisation.unique()),
    "cats": sorted(df.Category.unique()),
    "periods": sorted(df.Data_collection_period.unique()),
    "sources": sorted(df.Source.unique()),
}
IDX = {k: {v: i for i, v in enumerate(vals)} for k, vals in DIMS.items()}
IND_INDEX = {r["name"]: i for i, r in enumerate(records)}

rows = []
for r in df.itertuples(index=False):
    rows.append([
        IND_INDEX[r.Indicator],
        IDX["dates"][r.Date],
        IDX["ages"][r.Age],
        IDX["eths"][r.Ethnicity],
        IDX["genders"][r.Gender],
        1 if r.Disability_status == "Disabled" else 0,
        round(float(r.val), 1),
        None if pd.isna(r.low) else round(float(r.low), 1),
        None if pd.isna(r.high) else round(float(r.high), 1),
        IDX["std"][r.Standardisation],
        IDX["cats"][r.Category],
        IDX["periods"][r.Data_collection_period],
        IDX["sources"][r.Source],
    ])

(DATA / "indicators.json").write_text(
    json.dumps({"indicators": records}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
(DATA / "rows.json").write_text(
    json.dumps({"dims": DIMS, "rows": rows}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

print(f"indicators : {len(records)}")
print(f"rows kept  : {len(rows):,} (disabled / non-disabled only)")
print(f"rows.json  : {(DATA/'rows.json').stat().st_size/1024:.0f} KB")
print(f"ind.json   : {(DATA/'indicators.json').stat().st_size/1024:.0f} KB")
print("\ndates:", DIMS["dates"])
