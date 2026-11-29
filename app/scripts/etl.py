"""Compatibility wrapper delegating `npm run data` to standalone `dashboard/pipeline`."""

import argparse
import sys
from pathlib import Path

APP_DIR = Path(__file__).resolve().parent.parent
STANDALONE_PIPELINE = APP_DIR.parent / "pipeline"
if str(STANDALONE_PIPELINE) not in sys.path:
    sys.path.insert(0, str(STANDALONE_PIPELINE))

from nzds_pipeline.__main__ import main as _pipeline_main  # noqa: E402
from nzds_pipeline.exporter import date_key, slug  # noqa: E402, F401


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Delegate ETL to standalone nzds_pipeline")
    parser.add_argument("--refresh", action="store_true", help="Fetch live upstream data")
    args = parser.parse_args(argv)
    cli_args = ["run", "--refresh"] if args.refresh else ["run"]
    _pipeline_main(cli_args)


if __name__ == "__main__":
    main()
