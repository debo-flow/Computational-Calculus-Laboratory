from __future__ import annotations
import importlib.util, os, platform, subprocess, sys
from pathlib import Path

root = Path(__file__).resolve().parent.parent
sep = ";" if os.name == "nt" else ":"
cmd = [
    sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean",
    "--name", "ComputationalCalculusLab",
    "--add-data", f"{root / 'lab_app' / 'static'}{sep}lab_app/static",
]
for pkg in ("lab_app", "calculus", "numerical", "visualization", "benchmarks"):
    cmd += ["--collect-submodules", pkg]
if importlib.util.find_spec("webview"):
    cmd += ["--collect-all", "webview"]
cmd += ["--onefile", "--windowed"] if platform.system() == "Windows" else (
    ["--windowed"] if platform.system() == "Darwin" else ["--onefile"]
)
cmd.append(str(root / "app.py"))
raise SystemExit(subprocess.call(cmd, cwd=str(root)))
