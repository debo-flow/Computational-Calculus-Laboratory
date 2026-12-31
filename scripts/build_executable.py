#!/usr/bin/env python3
"""
Build a standalone native executable for the current OS using PyInstaller.
  - Windows -> dist/ComputationalCalculusLab.exe
  - macOS   -> dist/ComputationalCalculusLab.app
  - Linux   -> dist/ComputationalCalculusLab

Prerequisites:
  pip install -e ".[desktop,package]"
"""
from __future__ import annotations

import os
import platform
import subprocess
import sys
from pathlib import Path


def main() -> int:
    root = Path(__file__).resolve().parent.parent
    static_dir = root / "lab_app" / "static"
    sep = ";" if os.name == "nt" else ":"

    cmd = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconfirm",
        "--clean",
        "--name",
        "ComputationalCalculusLab",
        "--add-data",
        f"{static_dir}{sep}lab_app/static",
        "--hidden-import",
        "lab_app.server",
        "--hidden-import",
        "lab_app.api_handlers",
    ]
    if platform.system() in ("Windows", "Darwin"):
        cmd.append("--windowed")
    else:
        cmd.append("--onefile")
    cmd.append(str(root / "app.py"))

    print("Running:", " ".join(cmd))
    return subprocess.call(cmd, cwd=str(root))


if __name__ == "__main__":
    raise SystemExit(main())
