"""Ensure nbclient executes notebooks using the active sys.executable interpreter rather than a stale user kernelspec."""

from __future__ import annotations

import json
import os
import sys
import tempfile
from pathlib import Path


def ensure_current_python_kernel() -> None:
    tmp_jupyter = Path(tempfile.gettempdir()) / "nzds_jupyter_path"
    kernel_dir = tmp_jupyter / "kernels" / "python3"
    kernel_dir.mkdir(parents=True, exist_ok=True)
    spec = {
        "argv": [sys.executable, "-m", "ipykernel_launcher", "-f", "{connection_file}"],
        "display_name": "Python 3",
        "language": "python",
    }
    (kernel_dir / "kernel.json").write_text(json.dumps(spec), encoding="utf-8")
    existing = os.environ.get("JUPYTER_PATH", "")
    os.environ["JUPYTER_PATH"] = f"{tmp_jupyter}{os.pathsep}{existing}" if existing else str(tmp_jupyter)
