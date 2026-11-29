"""Ministry of Health — New Zealand Health Survey (NZHS) CSV connector -> Bronze PyArrow table."""

from __future__ import annotations

import csv
import os
import urllib.request
from pathlib import Path
from typing import Any

import pyarrow as pa

CACHE_FILE = "moh_nzhs_sample.csv"


def _parse_float(raw: str) -> float | None:
    s = (raw or "").strip()
    if not s or s.upper() in {"NULL", "NA", "S", ".."}:
        return None
    return float(s)


def fetch_moh_nzhs_bronze(cache_dir: Path, refresh: bool = False) -> tuple[pa.Table, dict[str, Any]]:
    cache_dir.mkdir(parents=True, exist_ok=True)
    cache_path = cache_dir / CACHE_FILE
    url = os.environ.get("MOH_NZHS_CSV_URL", "").strip()
    endpoint = url or "https://www.health.govt.nz (NZHS Annual Data Explorer CSV)"
    status = "cached"
    provenance = "cache:moh_nzhs_sample.csv"

    if refresh and url:
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "nzds-pipeline/1.0"})
            with urllib.request.urlopen(req, timeout=20) as resp:
                cache_path.write_bytes(resp.read())
            status = "live"
            provenance = "live:moh_nzhs_csv"
        except Exception:
            status = "fallback_cache"

    rows = []
    with cache_path.open("r", encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            rows.append(
                {
                    "source_id": "moh_nzhs",
                    "source_name": "Ministry of Health - NZHS",
                    "indicator": r["Indicator"].strip(),
                    "age": r.get("Age", "15 years and over").strip(),
                    "ethnicity": r.get("Ethnicity", "All").strip(),
                    "gender": r.get("Gender", "All").strip(),
                    "disability_status": r["Population"].strip(),
                    "standardisation": r.get("Standardisation", "Non-standardised").strip(),
                    "category": r.get("Category", "No category").strip(),
                    "collection_period": r.get("Data_collection_period", "1 year").strip(),
                    "date": r["Year"].strip(),
                    "geography": "New Zealand",
                    "value": _parse_float(r.get("Percent", "")),
                    "low": _parse_float(r.get("Lower_CI", "")),
                    "high": _parse_float(r.get("Upper_CI", "")),
                    "provenance": provenance,
                }
            )

    schema = pa.schema(
        [
            ("source_id", pa.string()),
            ("source_name", pa.string()),
            ("indicator", pa.string()),
            ("age", pa.string()),
            ("ethnicity", pa.string()),
            ("gender", pa.string()),
            ("disability_status", pa.string()),
            ("standardisation", pa.string()),
            ("category", pa.string()),
            ("collection_period", pa.string()),
            ("date", pa.string()),
            ("geography", pa.string()),
            ("value", pa.float64()),
            ("low", pa.float64()),
            ("high", pa.float64()),
            ("provenance", pa.string()),
        ]
    )
    meta = {
        "id": "moh_nzhs",
        "source": "Ministry of Health - NZHS",
        "status": status,
        "endpoint": endpoint,
        "rows": len(rows),
    }
    return pa.Table.from_pylist(rows, schema=schema), meta
