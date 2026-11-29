"""Rebuild and execute all 3 NZDS notebooks from gold/outcomes_mart (v2) and verify outputs & exported figures."""

import subprocess
import sys
from pathlib import Path

BUILD_DIR = Path(__file__).resolve().parent

for script in ("build_01_eda.py", "build_02_bayesian.py", "build_03_strategy.py", "build_excel_validation.py", "verify_all.py", "render_pdfs.py"):
    print(f"=== Running {script} ===", flush=True)
    res = subprocess.run([sys.executable, str(BUILD_DIR / script)], check=True)
