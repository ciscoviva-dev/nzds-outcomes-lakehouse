"""Export Gold Delta tables to analytical CSVs and the Next.js static JSON bundle."""

from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timezone
from typing import Any

import pandas as pd

from .config import PipelineConfig
from .lakehouse import Lakehouse


def slug(text: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    if len(s) <= 70:
        return s
    return f"{s[:63].rstrip('-')}-{hashlib.sha1(text.encode()).hexdigest()[:6]}"


def date_key(d: str) -> tuple[int, int]:
    m = re.match(r"(\d{4})(?:\s*Q([1-4]))?", d or "")
    return (int(m.group(1)), int(m.group(2) or 4)) if m else (0, 0)


def geo_key(g: str) -> tuple[int, str]:
    if g == "New Zealand":
        return (0, g)
    if "(Health Region)" in g:
        return (2, g)
    return (1, g)


def export_outputs(
    lake: Lakehouse,
    config: PipelineConfig,
    mode: str = "offline_cache",
    adapter_statuses: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    config.exports_dir.mkdir(parents=True, exist_ok=True)
    config.app_data_dir.mkdir(parents=True, exist_ok=True)

    mart_df = lake.open("gold", "outcomes_mart").to_pandas()
    excl_df = lake.open("silver", "excluded_indicators").to_pandas()
    rec_df = lake.open("gold", "reconciliation_audit").to_pandas()
    base_raw_df = lake.open("bronze", "whaikaha_baseline").to_pandas()

    if lake.exists("gold", "disability_demand_projections"):
        proj_df = lake.open("gold", "disability_demand_projections").to_pandas()
        proj_sorted = proj_df.sort_values(["flow_id", "geography", "scenario", "life_stage", "year"])
        proj_sorted.to_csv(config.exports_dir / "nzds_disability_projections_2023_2053.csv", index=False, encoding="utf-8")

    # 1. Analytical CSV export for notebooks & briefings
    mart_sorted = mart_df.sort_values(
        ["tier", "outcome_area", "indicator", "geography", "date", "disability_status"]
    )
    mart_csv_path = config.exports_dir / "nzds_canonical_mart.csv"
    mart_sorted.to_csv(mart_csv_path, index=False, encoding="utf-8")

    # 2. Suppressed counts per indicator (before dropping NaN values)
    suppressed_by_ind = (
        mart_df.assign(is_sup=lambda d: d["suppression"].fillna("").str.strip() == "S")
        .groupby("indicator")["is_sup"]
        .sum()
        .to_dict()
    )

    valid_df = mart_df[mart_df["value"].notna()].copy()

    records: list[dict[str, Any]] = []
    for indicator, group in valid_df.groupby("indicator"):
        tier = str(group["tier"].mode().iloc[0])
        prov = sorted(set(str(x) for x in group["provenance"].unique()))
        records.append(
            {
                "id": slug(str(indicator)),
                "name": str(indicator),
                "area": str(group["outcome_area"].mode().iloc[0]),
                "measureType": str(group["measure_type"].mode().iloc[0]),
                "tier": tier,
                "provenance": prov[0] if len(prov) == 1 else "; ".join(prov),
                "unit": str(group["unit"].mode().iloc[0]),
                "sources": sorted(str(x) for x in group["source"].unique()),
                "periods": int(group["date"].nunique()),
                "rows": int(len(group)),
                "suppressed": int(suppressed_by_ind.get(indicator, 0)),
                "geographies": sorted((str(x) for x in group["geography"].unique()), key=geo_key),
                "ages": sorted(str(x) for x in group["age"].unique()),
                "ethnicities": sorted(str(x) for x in group["ethnicity"].unique()),
                "genders": sorted(str(x) for x in group["gender"].unique()),
                "dates": sorted((str(x) for x in group["date"].unique()), key=date_key),
                "collectionPeriods": sorted(str(x) for x in group["collection_period"].unique()),
                "standardisations": sorted(str(x) for x in group["standardisation"].unique()),
                "categories": sorted(str(x) for x in group["category"].unique()),
            }
        )

    records.sort(key=lambda r: (r["area"], r["tier"] != "baseline", r["measureType"] != "Primary", r["name"]))

    excluded = [
        {
            "name": str(r.name),
            "area": str(r.area),
            "measureType": str(r.measure_type),
            "statuses": [s.strip() for s in str(r.statuses).split(",") if s.strip()],
        }
        for r in excl_df.itertuples(index=False)
    ]
    excluded.sort(key=lambda r: (r["area"], r["name"]))

    dims = {
        "dates": sorted((str(x) for x in valid_df["date"].unique()), key=date_key),
        "ages": sorted(str(x) for x in valid_df["age"].unique()),
        "eths": sorted(str(x) for x in valid_df["ethnicity"].unique()),
        "genders": sorted(str(x) for x in valid_df["gender"].unique()),
        "std": sorted(str(x) for x in valid_df["standardisation"].unique()),
        "cats": sorted(str(x) for x in valid_df["category"].unique()),
        "periods": sorted(str(x) for x in valid_df["collection_period"].unique()),
        "sources": sorted(str(x) for x in valid_df["source"].unique()),
        "geos": sorted((str(x) for x in valid_df["geography"].unique()), key=geo_key),
    }
    idx = {k: {v: i for i, v in enumerate(vals)} for k, vals in dims.items()}
    ind_index = {r["name"]: i for i, r in enumerate(records)}

    rows_out = []
    for r in valid_df.itertuples(index=False):
        decimals = 2 if str(r.unit) == "Hourly dollars" else 1
        rows_out.append(
            [
                ind_index[str(r.indicator)],
                idx["dates"][str(r.date)],
                idx["ages"][str(r.age)],
                idx["eths"][str(r.ethnicity)],
                idx["genders"][str(r.gender)],
                1 if str(r.disability_status) == "Disabled" else 0,
                round(float(r.value), decimals),
                None if pd.isna(r.low) else round(float(r.low), decimals),
                None if pd.isna(r.high) else round(float(r.high), decimals),
                idx["std"][str(r.standardisation)],
                idx["cats"][str(r.category)],
                idx["periods"][str(r.collection_period)],
                idx["sources"][str(r.source)],
                idx["geos"][str(r.geography)],
            ]
        )

    # 3. Reconciliation & Medallion provenance manifest
    base_counts = base_raw_df.groupby("source").size().sort_values(ascending=False).to_dict()
    ext_counts = valid_df[valid_df["tier"] == "extended"].groupby("source").size().to_dict()

    rec_by_source: dict[str, dict[str, int]] = {}
    if not rec_df.empty:
        for src_name, g in rec_df.groupby("source_name"):
            rec_by_source[str(src_name)] = {
                "upstreamRows": int(len(g)),
                "exactMatches": int((g["status"] == "exact").sum()),
                "roundingDiffs": int((g["status"] == "rounding").sum()),
                "materialDrifts": int((g["status"] == "drift").sum()),
                "upstreamOnly": int((g["status"] == "upstream_only").sum()),
            }

    adapters = adapter_statuses or []
    adapter_status_by_src: dict[str, str] = {}
    for a in adapters:
        adapter_status_by_src[a["source"]] = a["status"]

    baseline_recs = [r for r in records if r["tier"] == "baseline"]
    extended_recs = [r for r in records if r["tier"] == "extended"]

    uri_display = (
        config.lakehouse_uri
        if "://" in config.lakehouse_uri
        else "dashboard/pipeline/lakehouse (local Delta Lake)"
    )

    manifest = {
        "generatedAt": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
        "engine": "python-deltalake",
        "lakehouseUri": uri_display,
        "mode": mode,
        "tableVersions": lake.version_summary(),
        "summary": {
            "baselineIndicators": len(baseline_recs),
            "extendedIndicators": len(extended_recs),
            "totalIndicators": len(records),
            "baselineRows": int((valid_df["tier"] == "baseline").sum()),
            "extendedRows": int((valid_df["tier"] == "extended").sum()),
            "totalRows": len(rows_out),
            "baselineSuppressed": sum(r["suppressed"] for r in baseline_recs),
            "extendedSuppressed": sum(r["suppressed"] for r in extended_recs),
            "geographies": len(dims["geos"]),
        },
        "adapters": adapters,
        "sources": [
            {
                "name": str(src),
                "baselineRows": int(cnt),
                "extendedRows": int(ext_counts.get(src, 0)),
                "verification": (
                    "Baseline + Delta Lakehouse extended"
                    if int(ext_counts.get(src, 0)) > 0
                    else ("Baseline + Upstream verified" if src in rec_by_source else "Baseline CSV")
                ),
                "adapterStatus": adapter_status_by_src.get(str(src), "baseline_only"),
                "reconciliation": rec_by_source.get(str(src)),
            }
            for src, cnt in base_counts.items()
        ],
    }

    (config.app_data_dir / "indicators.json").write_text(
        json.dumps({"indicators": records, "excluded": excluded}, ensure_ascii=False, separators=(",", ":")),
        encoding="utf-8",
    )
    (config.app_data_dir / "rows.json").write_text(
        json.dumps({"dims": dims, "rows": rows_out}, ensure_ascii=False, separators=(",", ":")),
        encoding="utf-8",
    )
    (config.app_data_dir / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return manifest
