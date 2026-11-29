"""Delta Lakehouse engine: ACID reads/writes/merges, time-travel history, and ANSI SQL QueryBuilder."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pyarrow as pa
from deltalake import DeltaTable, QueryBuilder, write_deltalake

from .config import PipelineConfig, SQL_DIR


class Lakehouse:
    """Cloud-portable Medallion wrapper over delta-rs and DataFusion QueryBuilder."""

    def __init__(self, config: PipelineConfig) -> None:
        self.config = config

    def uri(self, layer: str, name: str) -> str:
        return self.config.table_uri(layer, name)

    def exists(self, layer: str, name: str) -> bool:
        return DeltaTable.is_deltatable(self.uri(layer, name), storage_options=self.config.storage_options)

    def open(self, layer: str, name: str, version: int | None = None) -> DeltaTable:
        return DeltaTable(
            self.uri(layer, name),
            version=version,
            storage_options=self.config.storage_options,
        )

    def overwrite(self, layer: str, name: str, table: pa.Table) -> DeltaTable:
        uri = self.uri(layer, name)
        if "://" not in uri:
            Path(uri).mkdir(parents=True, exist_ok=True)
        write_deltalake(
            uri,
            table,
            mode="overwrite",
            schema_mode="overwrite",
            storage_options=self.config.storage_options,
        )
        return self.open(layer, name)

    def merge_upsert(
        self,
        layer: str,
        name: str,
        source: pa.Table,
        key_columns: list[str],
    ) -> dict[str, Any]:
        """Idempotent ACID MERGE upsert into a Delta table (creates table on first run)."""
        if not self.exists(layer, name):
            dt = self.overwrite(layer, name, source)
            return {"operation": "create", "version": dt.version(), "rows": source.num_rows}

        dt = self.open(layer, name)
        predicate = " AND ".join(f"t.{col} = s.{col}" for col in key_columns)
        metrics = (
            dt.merge(
                source=source,
                predicate=predicate,
                source_alias="s",
                target_alias="t",
            )
            .when_matched_update_all()
            .when_not_matched_insert_all()
            .execute()
        )
        dt.update_incremental()
        return {"operation": "merge", "version": dt.version(), **metrics}

    def query_sql(self, sql: str, tables: dict[str, tuple[str, str] | DeltaTable]) -> pa.Table:
        """Execute ANSI SQL over registered Delta tables via deltalake.QueryBuilder."""
        qb = QueryBuilder()
        for alias, ref in tables.items():
            dt = ref if isinstance(ref, DeltaTable) else self.open(ref[0], ref[1])
            qb.register(alias, dt)
        return pa.table(qb.execute(sql))

    def run_sql_file(self, sql_filename: str, tables: dict[str, tuple[str, str] | DeltaTable]) -> pa.Table:
        sql_path = SQL_DIR / sql_filename
        sql_text = sql_path.read_text(encoding="utf-8")
        return self.query_sql(sql_text, tables)

    def history(self, layer: str, name: str, limit: int = 10) -> list[dict[str, Any]]:
        if not self.exists(layer, name):
            return []
        return self.open(layer, name).history(limit=limit)

    def version_summary(self) -> dict[str, int]:
        """Return current Delta log version for every active Medallion table."""
        targets = [
            ("bronze", "whaikaha_baseline"),
            ("bronze", "stats_nz_raw"),
            ("bronze", "moh_nzhs_raw"),
            ("bronze", "meta_dimensions"),
            ("bronze", "meta_codelists"),
            ("silver", "observations"),
            ("silver", "excluded_indicators"),
            ("gold", "outcomes_mart"),
            ("gold", "disability_demand_projections"),
            ("gold", "reconciliation_audit"),
        ]
        out: dict[str, int] = {}
        for layer, name in targets:
            if self.exists(layer, name):
                out[f"{layer}/{name}"] = self.open(layer, name).version()
        return out
