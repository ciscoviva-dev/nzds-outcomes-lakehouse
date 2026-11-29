"""Configuration, .env loading, and cloud-portable LAKEHOUSE_URI / Azure storage_options."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

PACKAGE_DIR = Path(__file__).resolve().parent
PIPELINE_ROOT = PACKAGE_DIR.parent
DASHBOARD_ROOT = PIPELINE_ROOT.parent
APP_DIR = DASHBOARD_ROOT / "app"
BASELINE_CSV = DASHBOARD_ROOT / "NZDS-2026-2030-outcomes-monitoring-dashboard-data.csv"
RAW_CACHE_DIR = PIPELINE_ROOT / "raw_cache"
EXPORTS_DIR = PIPELINE_ROOT / "exports"
APP_DATA_DIR = APP_DIR / "src" / "data"
SQL_DIR = PACKAGE_DIR / "sql"


def load_dotenv() -> None:
    """Load environment variables from pipeline or app .env / .env.local files."""
    candidates = [
        PIPELINE_ROOT / ".env",
        PIPELINE_ROOT / ".env.local",
        APP_DIR / ".env",
        APP_DIR / ".env.local",
    ]
    for path in candidates:
        if not path.exists():
            continue
        for line in path.read_text(encoding="utf-8").splitlines():
            s = line.strip()
            if not s or s.startswith("#") or "=" not in s:
                continue
            k, v = s.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def resolve_storage_options(uri: str, env: dict[str, str] | None = None) -> dict[str, str] | None:
    """Build delta-rs storage_options for Azure ADLS Gen2 (abfss:// / az://) or S3/GCS."""
    e = env if env is not None else os.environ
    scheme = uri.split("://", 1)[0].lower() if "://" in uri else "file"

    if scheme in {"abfss", "abfs", "az", "adl"}:
        opts: dict[str, str] = {}
        mapping = {
            "AZURE_STORAGE_ACCOUNT_NAME": "account_name",
            "AZURE_STORAGE_ACCOUNT_KEY": "account_key",
            "AZURE_STORAGE_SAS_KEY": "sas_key",
            "AZURE_CLIENT_ID": "client_id",
            "AZURE_CLIENT_SECRET": "client_secret",
            "AZURE_TENANT_ID": "tenant_id",
            "AZURE_USE_AZURE_CLI": "use_azure_cli",
        }
        for env_key, opt_key in mapping.items():
            val = e.get(env_key, "").strip()
            if val:
                opts[opt_key] = val
        # Extract account_name from abfss://container@account.dfs.core.windows.net/... if omitted
        if "account_name" not in opts and "@" in uri and ".dfs.core.windows.net" in uri:
            after_at = uri.split("@", 1)[1]
            opts["account_name"] = after_at.split(".dfs.core.windows.net", 1)[0]
        return opts or None

    return None


@dataclass(frozen=True)
class PipelineConfig:
    lakehouse_uri: str
    storage_options: dict[str, str] | None
    raw_cache_dir: Path
    exports_dir: Path
    app_data_dir: Path
    baseline_csv: Path
    stats_nz_api_key: str

    @classmethod
    def from_env(cls, lakehouse_uri: str | None = None) -> PipelineConfig:
        load_dotenv()
        uri = (lakehouse_uri or os.environ.get("LAKEHOUSE_URI", "")).strip()
        if not uri:
            uri = str(PIPELINE_ROOT / "lakehouse")
        return cls(
            lakehouse_uri=uri,
            storage_options=resolve_storage_options(uri),
            raw_cache_dir=RAW_CACHE_DIR,
            exports_dir=EXPORTS_DIR,
            app_data_dir=APP_DATA_DIR,
            baseline_csv=BASELINE_CSV,
            stats_nz_api_key=os.environ.get("STATS_NZ_API_KEY", "").strip(),
        )

    def table_uri(self, layer: str, name: str) -> str:
        base = self.lakehouse_uri.rstrip("/\\")
        if "://" in base:
            return f"{base}/{layer}/{name}"
        return str(Path(base) / layer / name)
