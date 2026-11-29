"""Canonical Whaikaha baseline CSV connector -> Bronze PyArrow tables."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pyarrow as pa


def load_whaikaha_bronze(csv_path: Path) -> tuple[pa.Table, pa.Table]:
    """Load Whaikaha baseline CSV into Bronze observations + Silver excluded_indicators PyArrow tables."""
    raw_df = pd.read_csv(csv_path, dtype=str, keep_default_na=False)
    raw_df["Source"] = raw_df.Source.str.strip()
    raw_df["val"] = pd.to_numeric(raw_df.Indicator_value, errors="coerce")
    raw_df["low"] = pd.to_numeric(raw_df.Indicator_value_low, errors="coerce")
    raw_df["high"] = pd.to_numeric(raw_df.Indicator_value_high, errors="coerce")

    arm_df = raw_df[raw_df.Disability_status.isin(["Disabled", "Non-disabled"])].copy()
    both_arms = (
        arm_df.groupby("Indicator")["Disability_status"]
        .apply(lambda s: {"Disabled", "Non-disabled"}.issubset(set(s)))
    )
    included_names = set(both_arms[both_arms].index)

    excluded_rows = []
    for indicator, group in raw_df.groupby("Indicator"):
        if indicator not in included_names:
            excluded_rows.append(
                {
                    "name": str(indicator),
                    "area": str(group.Outcome_area.mode().iloc[0]),
                    "measure_type": str(group.Measure_type.mode().iloc[0]),
                    "statuses": ", ".join(sorted(group.Disability_status.unique())),
                }
            )
    excluded_rows.sort(key=lambda r: (r["area"], r["name"]))

    obs_records = []
    for r in raw_df.itertuples(index=False):
        obs_records.append(
            {
                "indicator": str(r.Indicator),
                "source": str(r.Source),
                "outcome_area": str(r.Outcome_area),
                "measure_type": str(r.Measure_type),
                "gender": str(r.Gender),
                "age": str(r.Age),
                "ethnicity": str(r.Ethnicity),
                "disability_status": str(r.Disability_status),
                "category": str(r.Category),
                "standardisation": str(r.Standardisation),
                "collection_period": str(r.Data_collection_period),
                "date": str(r.Date),
                "geography": "New Zealand",
                "unit": str(r.Indicator_units),
                "value": None if pd.isna(r.val) else float(r.val),
                "low": None if pd.isna(r.low) else float(r.low),
                "high": None if pd.isna(r.high) else float(r.high),
                "suppression": str(r.Suppression).strip(),
                "is_both_arms": 1 if r.Indicator in included_names else 0,
            }
        )

    obs_schema = pa.schema(
        [
            ("indicator", pa.string()),
            ("source", pa.string()),
            ("outcome_area", pa.string()),
            ("measure_type", pa.string()),
            ("gender", pa.string()),
            ("age", pa.string()),
            ("ethnicity", pa.string()),
            ("disability_status", pa.string()),
            ("category", pa.string()),
            ("standardisation", pa.string()),
            ("collection_period", pa.string()),
            ("date", pa.string()),
            ("geography", pa.string()),
            ("unit", pa.string()),
            ("value", pa.float64()),
            ("low", pa.float64()),
            ("high", pa.float64()),
            ("suppression", pa.string()),
            ("is_both_arms", pa.int64()),
        ]
    )
    excl_schema = pa.schema(
        [
            ("name", pa.string()),
            ("area", pa.string()),
            ("measure_type", pa.string()),
            ("statuses", pa.string()),
        ]
    )
    return pa.Table.from_pylist(obs_records, schema=obs_schema), pa.Table.from_pylist(excluded_rows, schema=excl_schema)
