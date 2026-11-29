"""CLI entrypoint for `python -m nzds_pipeline`."""

from __future__ import annotations

import argparse
import json
import sys

from .config import PipelineConfig
from .exporter import export_outputs
from .lakehouse import Lakehouse
from .pipeline import run_all, step_reconcile, step_sync, step_transform

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        prog="nzds_pipeline",
        description="Standalone Python + Delta Lakehouse Medallion pipeline for NZDS outcomes",
    )
    sub = parser.add_subparsers(dest="command")

    p_sync = sub.add_parser("sync", help="Ingest baseline and Stats NZ / MoH data into Bronze Delta tables")
    p_sync.add_argument("--refresh", action="store_true", help="Fetch live SDMX DSDs and observations from APIs")
    p_sync.add_argument("--lakehouse-uri", default=None, help="Override LAKEHOUSE_URI (e.g. abfss://...)")

    p_trans = sub.add_parser("transform", help="Run Silver & Gold SQL transformations and ACID MERGE")
    p_trans.add_argument("--lakehouse-uri", default=None)

    p_rec = sub.add_parser("reconcile", help="Run SQL reconciliation audit into gold/reconciliation_audit")
    p_rec.add_argument("--lakehouse-uri", default=None)

    p_exp = sub.add_parser("export", help="Export analytical CSVs and Next.js static JSON bundle")
    p_exp.add_argument("--lakehouse-uri", default=None)

    p_hist = sub.add_parser("history", help="Inspect Delta Lake time-travel commit history for a table")
    p_hist.add_argument("table", nargs="?", default="gold/outcomes_mart", help="Layer/table (e.g. gold/outcomes_mart)")
    p_hist.add_argument("--lakehouse-uri", default=None)

    p_run = sub.add_parser("run", help="Execute full sync -> transform -> reconcile -> export pipeline")
    p_run.add_argument("--refresh", action="store_true", help="Fetch live upstream data before building")
    p_run.add_argument("--lakehouse-uri", default=None, help="Override LAKEHOUSE_URI (e.g. abfss://...)")

    args = parser.parse_args(argv)
    cmd = args.command or "run"
    uri = getattr(args, "lakehouse_uri", None)

    if cmd == "run":
        manifest = run_all(refresh=getattr(args, "refresh", False), lakehouse_uri=uri)
        s = manifest["summary"]
        print(f"engine       : {manifest['engine']} ({manifest['mode']})")
        print(f"lakehouse    : {manifest['lakehouseUri']}")
        print(f"indicators   : {s['totalIndicators']} ({s['baselineIndicators']} baseline + {s['extendedIndicators']} extended)")
        print(f"observations : {s['totalRows']:,} ({s['baselineRows']:,} baseline + {s['extendedRows']:,} extended)")
        print(f"geographies  : {s['geographies']} (National + 16 Regional Councils + 4 Health Regions)")
        print(f"versions     : {manifest['tableVersions']}")
        return

    config = PipelineConfig.from_env(lakehouse_uri=uri)
    lake = Lakehouse(config)

    if cmd == "sync":
        statuses = step_sync(lake, config, refresh=args.refresh)
        for st in statuses:
            print(f"  {st['id']:25s} -> {st['status']} ({st['rows']:,} rows)")
    elif cmd == "transform":
        res = step_transform(lake)
        print("gold/outcomes_mart:", res)
    elif cmd == "reconcile":
        n = step_reconcile(lake)
        print(f"gold/reconciliation_audit: {n} rows")
    elif cmd == "export":
        status_file = config.raw_cache_dir / "_last_sync_status.json"
        statuses = json.loads(status_file.read_text(encoding="utf-8")) if status_file.exists() else []
        m = export_outputs(lake, config, mode="offline_cache", adapter_statuses=statuses)
        print(f"exported {m['summary']['totalIndicators']} indicators and {m['summary']['totalRows']:,} rows")
    elif cmd == "history":
        layer, name = args.table.split("/", 1)
        hist = lake.history(layer, name)
        print(json.dumps(hist, indent=2, default=str))


if __name__ == "__main__":
    main()
