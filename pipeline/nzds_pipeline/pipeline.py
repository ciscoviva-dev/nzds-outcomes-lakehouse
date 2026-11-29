"""Medallion pipeline orchestration: Bronze ingestion -> Silver SQL -> Gold ACID Merge -> Export."""

from __future__ import annotations

import json
from typing import Any

from .config import PipelineConfig
from .connectors.moh_nzhs import fetch_moh_nzhs_bronze
from .connectors.stats_nz_sdmx import ingest_stats_nz_expansion_pack
from .connectors.whaikaha_csv import load_whaikaha_bronze
from .exporter import export_outputs
from .lakehouse import Lakehouse

OUTCOMES_MART_KEYS = [
    "tier",
    "indicator",
    "source",
    "date",
    "geography",
    "age",
    "ethnicity",
    "gender",
    "disability_status",
    "standardisation",
    "category",
    "collection_period",
]


def step_sync(lake: Lakehouse, config: PipelineConfig, refresh: bool = False) -> list[dict[str, Any]]:
    """Stage Whaikaha baseline, MoH NZHS, and Stats NZ Expansion Pack + DSD metadata into Bronze Delta tables."""
    whaikaha_obs, excluded = load_whaikaha_bronze(config.baseline_csv)
    lake.overwrite("bronze", "whaikaha_baseline", whaikaha_obs)
    lake.overwrite("silver", "excluded_indicators", excluded)

    moh_tbl, moh_meta = fetch_moh_nzhs_bronze(config.raw_cache_dir, refresh=refresh)
    lake.overwrite("bronze", "moh_nzhs_raw", moh_tbl)

    snz_tables, snz_statuses = ingest_stats_nz_expansion_pack(
        cache_dir=config.raw_cache_dir,
        api_key=config.stats_nz_api_key,
        refresh=refresh,
    )
    for name, arrow_tbl in snz_tables.items():
        lake.overwrite("bronze", name, arrow_tbl)

    statuses = [moh_meta, *snz_statuses]
    status_cache = config.raw_cache_dir / "_last_sync_status.json"
    status_cache.write_text(json.dumps(statuses, indent=2), encoding="utf-8")
    return statuses


def step_transform(lake: Lakehouse) -> dict[str, Any]:
    """Execute Silver and Gold ANSI SQL transformations via deltalake.QueryBuilder and ACID MERGE."""
    silver_hlfs = lake.run_sql_file(
        "silver_hlfs_income.sql",
        {
            "stats_nz_hlfs_raw": ("bronze", "stats_nz_hlfs_raw"),
            "meta_codelists": ("bronze", "meta_codelists"),
        },
    )
    lake.overwrite("silver", "hlfs_income", silver_hlfs)

    silver_census = lake.run_sql_file(
        "silver_census_rates.sql",
        {
            "stats_nz_census_raw": ("bronze", "stats_nz_census_raw"),
            "meta_census_specs": ("bronze", "meta_census_specs"),
            "meta_codelists": ("bronze", "meta_codelists"),
        },
    )
    lake.overwrite("silver", "census_rates", silver_census)

    gold_obs = lake.run_sql_file(
        "gold_outcomes_mart.sql",
        {
            "whaikaha_baseline": ("bronze", "whaikaha_baseline"),
            "silver_hlfs": ("silver", "hlfs_income"),
            "silver_census": ("silver", "census_rates"),
        },
    )
    lake.overwrite("silver", "observations", gold_obs)

    merge_metrics = lake.merge_upsert(
        "gold",
        "outcomes_mart",
        source=gold_obs,
        key_columns=OUTCOMES_MART_KEYS,
    )

    gold_proj = lake.run_sql_file(
        "gold_population_projections.sql",
        {
            "stats_nz_age_prev_raw": ("bronze", "stats_nz_age_prev_raw"),
            "stats_nz_poppr_raw": ("bronze", "stats_nz_poppr_raw"),
        },
    )
    lake.merge_upsert(
        "gold",
        "disability_demand_projections",
        source=gold_proj,
        key_columns=["flow_id", "geography", "year", "scenario", "life_stage"],
    )
    return merge_metrics


def step_reconcile(lake: Lakehouse) -> int:
    """Execute SQL reconciliation audit comparing upstream series against Whaikaha baseline."""
    rec_tbl = lake.run_sql_file(
        "gold_reconciliation.sql",
        {
            "whaikaha_baseline": ("bronze", "whaikaha_baseline"),
            "moh_nzhs_raw": ("bronze", "moh_nzhs_raw"),
            "silver_hlfs": ("silver", "hlfs_income"),
        },
    )
    lake.overwrite("gold", "reconciliation_audit", rec_tbl)
    return rec_tbl.num_rows


def run_all(refresh: bool = False, lakehouse_uri: str | None = None) -> dict[str, Any]:
    config = PipelineConfig.from_env(lakehouse_uri=lakehouse_uri)
    lake = Lakehouse(config)
    statuses = step_sync(lake, config, refresh=refresh)
    step_transform(lake)
    step_reconcile(lake)
    mode = "refresh" if refresh else "offline_cache"
    return export_outputs(lake, config, mode=mode, adapter_statuses=statuses)
