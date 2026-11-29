# NZDS Outcomes — Standalone Delta Lakehouse Pipeline

A standalone, cloud-portable **Python + Delta Lake (`delta-rs`)** Medallion pipeline (`bronze` → `silver` → `gold`) for monitoring outcomes across the New Zealand Disability Strategy 2026–2030.

Uses **`deltalake.QueryBuilder`** (embedded Rust DataFusion ANSI SQL engine) + **`pyarrow`** — zero Spark/JVM overhead, zero DuckDB, and 1-variable migration to **Azure Data Lake Storage Gen2 (`abfss://`)**, Azure Databricks, or Microsoft Fabric OneLake.

## Quickstart (Local)

```bash
cd pipeline

# Offline deterministic build from raw_cache/
python -m nzds_pipeline run

# Fetch live Stats NZ SDMX DSDs + filtered observations (reads STATS_NZ_API_KEY from .env.local)
python -m nzds_pipeline run --refresh

# Inspect Delta table time-travel history
python -m nzds_pipeline history gold/outcomes_mart
```

## Migrating to Azure Data Lake Storage Gen2

Set `LAKEHOUSE_URI` and Azure credentials in `.env` or environment variables—no Python or `.sql` changes required:

```env
LAKEHOUSE_URI=abfss://nzds@<storage_account>.dfs.core.windows.net/lakehouse
AZURE_STORAGE_ACCOUNT_NAME=<storage_account>
# Either account key, service principal, or Azure CLI auth:
AZURE_USE_AZURE_CLI=true
```

## Medallion Layers

- **`bronze/`**: `whaikaha_baseline`, `stats_nz_raw`, `moh_nzhs_raw`, `meta_dimensions`, `meta_codelists`
- **`silver/`**: `observations` (decoded SDMX labels, `numerator_count`, `"Total stated"` `denominator_count`, `'S'` suppression), `excluded_indicators`
- **`gold/`**: `outcomes_mart` (ACID `MERGE` upserted national + regional rates & multi-year series), `reconciliation_audit`
