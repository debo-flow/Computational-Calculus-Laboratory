#!/usr/bin/env python3
"""
Computational Calculus Laboratory — Cross-OS Entrypoint (Windows, macOS, Linux, iOS/Android PWA).
Zero Streamlit required.

Usage:
  python app.py                   # Native desktop window (with pywebview) or auto-opens browser
  python app.py --mode browser    # Open in default web browser
  python app.py --mode server --host 0.0.0.0 --port 8000   # Serve on LAN for iOS/Android/iPad
"""
from __future__ import annotations

import sys
from pathlib import Path

_ROOT = str(Path(__file__).resolve().parent)
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from lab_app.launcher import main  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(main())
