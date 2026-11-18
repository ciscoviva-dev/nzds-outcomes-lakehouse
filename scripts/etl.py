"""Builds the indicator catalogue for the dashboard from the NZDS outcomes CSV.

For every indicator we choose one defensible headline comparison:
  * the same source, period, age band, standardisation and category for both groups
  * prefer a 15-64 cohort, then 15+, then whichever single band has both arms
  * prefer age-standardised where the source publishes it
  * latest period available

Also emits, per indicator: a time series, cuts by age / gender / ethnicity, and the
suppression count — so the UI can show what is actually behind each number.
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
OUT = ROOT / "src" / "data" / "indicators.json"
OUT.parent.mkdir(parents=True, exist_ok=True)

df = pd.read_csv(CSV, dtype=str, keep_default_na=False)
df["Source"] = df.Source.str.strip()
df["val"] = pd.to_numeric(df.Indicator_value, errors="coerce")
df["low"] = pd.to_numeric(df.Indicator_value_low, errors="coerce")
df["high"] = pd.to_numeric(df.Indicator_value_high, errors="coerce")
df["is_suppressed"] = df.Suppression.str.strip().eq("S")

AGE_PREFERENCE = ["15-64 years", "15 years and over"]


def date_key(d: str):
    m = re.match(r"(\d{4})(?:\s*Q([1-4]))?", d or "")
    if not m:
        return (0, 0)
    return (int(m.group(1)), int(m.group(2) or 4))


def slug(text: str) -> str:
    """URL-safe, collision-free id. Long names are truncated but disambiguated with a hash."""
    s = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    if len(s) <= 70:
        return s
    digest = hashlib.sha1(text.encode("utf-8")).hexdigest()[:6]
    return f"{s[:63].rstrip('-')}-{digest}"


def pair_at(rows, source, date, age, std, cat):
    """Return (disabled_row, non_disabled_row) or None."""
    m = rows[
        (rows.Source == source) & (rows.Date == date) & (rows.Age == age)
        & (rows.Standardisation == std) & (rows.Category == cat)
        & (rows.Ethnicity == "All") & (rows.Gender == "All")
        & rows.Disability_status.isin(["Disabled", "Non-disabled"])
        & rows.val.notna()
    ]
    d = m[m.Disability_status == "Disabled"]
    n = m[m.Disability_status == "Non-disabled"]
    if len(d) == 1 and len(n) == 1:
        return d.iloc[0], n.iloc[0]
    return None


def choose(rows):
    """Pick the most defensible headline comparison for one indicator."""
    usable = rows[rows.val.notna() & rows.Disability_status.isin(["Disabled", "Non-disabled"])]
    if usable.empty:
        return None

    pairs = []
    combos = usable[["Source", "Date", "Age", "Standardisation", "Category"]].drop_duplicates()
    for _, c in combos.iterrows():
        r = pair_at(usable, c.Source, c.Date, c.Age, c.Standardisation, c.Category)
        if r:
            pairs.append((c.Source, c.Date, c.Age, c.Standardisation, c.Category, r[0], r[1]))
    if not pairs:
        return None

    def score(p):
        source, date, age, std, cat, d, n = p
        age_rank = AGE_PREFERENCE.index(age) if age in AGE_PREFERENCE else 2
        std_rank = 0 if std == "Age-standardised" else 1
        cat_rank = 0 if cat == "No category" else 1
        year, q = date_key(date)
        return (age_rank, std_rank, cat_rank, -year, -q)

    best = sorted(pairs, key=score)[0]
    return best


records = []
grouped = {ind: g for ind, g in df.groupby("Indicator")}

for indicator, rows in sorted(grouped.items()):
    best = choose(rows)
    area = rows.Outcome_area.mode().iloc[0]
    record = {
        "id": slug(indicator),
        "name": indicator,
        "area": area,
        "measureType": rows.Measure_type.mode().iloc[0],
        "unit": rows.Indicator_units.mode().iloc[0],
        "sources": sorted(rows.Source.unique()),
        "periods": int(rows.Date.nunique()),
        "rows": int(len(rows)),
        "suppressed": int(rows.is_suppressed.sum()),
        "comparable": best is not None,
    }

    if best:
        source, date, age, std, cat, d, n = best
        record.update({
            "source": source,
            "period": date,
            "cohort": age,
            "standardisation": std,
            "category": cat,
            "disabled": round(float(d.val), 1),
            "nonDisabled": round(float(n.val), 1),
            "gap": round(float(d.val - n.val), 1),
            "ciDisabled": [None if pd.isna(d.low) else round(float(d.low), 1),
                           None if pd.isna(d.high) else round(float(d.high), 1)],
            "ciNonDisabled": [None if pd.isna(n.low) else round(float(n.low), 1),
                              None if pd.isna(n.high) else round(float(n.high), 1)],
        })

        # time series on the same cohort / standardisation / category
        series = []
        for date2 in sorted(rows.Date.unique(), key=date_key):
            r = pair_at(rows, source, date2, age, std, cat)
            if r:
                series.append({
                    "period": date2,
                    "disabled": round(float(r[0].val), 1),
                    "nonDisabled": round(float(r[1].val), 1),
                })
        record["series"] = series

        # cuts on the same source/period/standardisation/category.
        # The dimensions being held constant must be pinned to "All", otherwise
        # each group contains many rows and nothing pairs.
        def cut(dim, exclude=("All",)):
            out = []
            sub = rows[(rows.Source == source) & (rows.Date == date)
                       & (rows.Standardisation == std) & (rows.Category == cat)
                       & rows.Disability_status.isin(["Disabled", "Non-disabled"])]
            if dim == "Age":
                sub = sub[(sub.Ethnicity == "All") & (sub.Gender == "All")]
            elif dim == "Gender":
                sub = sub[(sub.Age == age) & (sub.Ethnicity == "All")]
            elif dim == "Ethnicity":
                sub = sub[(sub.Age == age) & (sub.Gender == "All")]

            for value, grp in sub.groupby(dim):
                if value in exclude:
                    continue
                dv = grp[grp.Disability_status == "Disabled"].val.dropna()
                nv = grp[grp.Disability_status == "Non-disabled"].val.dropna()
                if len(dv) == 1 and len(nv) == 1:
                    out.append({
                        "label": value,
                        "disabled": round(float(dv.iloc[0]), 1),
                        "nonDisabled": round(float(nv.iloc[0]), 1),
                        "gap": round(float(dv.iloc[0] - nv.iloc[0]), 1),
                    })
            return sorted(out, key=lambda x: x["gap"])

        record["cuts"] = {
            "age": cut("Age"),
            "gender": cut("Gender"),
            "ethnicity": cut("Ethnicity"),
        }

    records.append(record)

comparable = [r for r in records if r["comparable"]]
payload = {
    "meta": {
        "source": "NZ Disability Strategy 2026-2030 outcomes monitoring dataset",
        "rows": int(len(df)),
        "indicators": len(records),
        "comparable": len(comparable),
        "sources": int(df.Source.nunique()),
        "suppressedCells": int(df.is_suppressed.sum()),
        "areas": sorted(df.Outcome_area.unique()),
    },
    "indicators": records,
}

OUT.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

print(f"indicators          {len(records)}")
print(f"comparable (both arms) {len(comparable)}")
print(f"with a time series  {sum(1 for r in comparable if len(r.get('series', [])) > 1)}")
print(f"wrote {OUT}  ({OUT.stat().st_size/1024:.0f} KB)")
print("\nsample:")
for r in comparable[:4]:
    print(f"  {r['area']:12} {r['cohort']:18} {r['period']:8} {r['disabled']:>5} vs {r['nonDisabled']:>5} "
          f"gap {r['gap']:>6}  {r['standardisation']}")
