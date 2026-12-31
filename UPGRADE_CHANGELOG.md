# Computational Calculus Laboratory v3.0 — Cross-OS Edition (Zero Streamlit)

## What Changed in v3.0
- **Streamlit Completely Removed**: Zero `streamlit` imports or dependencies anywhere in the codebase.
- **True Cross-OS Desktop + Mobile PWA Architecture (`lab_app/`)**:
  - Zero-dependency threaded backend (`lab_app/server.py` built on Python's stdlib `ThreadingHTTPServer`) serving all 9 interactive mathematical laboratories via JSON REST endpoints (`/api/*`).
  - Responsive Dark/Light mathematical workstation UI (`lab_app/static/`) with KaTeX LaTeX rendering (and offline fallback), instant preset chips, downloadable high-DPI plots, and PWA installability (`manifest.json` + `sw.js`).
  - **Windows, macOS, and Linux Native Window**: Install optional `pip install -e ".[desktop]"` (`pywebview`) and run `python app.py` to open a native OS desktop window (Edge WebView2 on Windows, Cocoa WebKit on macOS, GTK/Qt WebKit on Linux), or run with zero extra dependencies to auto-launch your system browser.
  - **iOS, iPadOS, Android, and ChromeOS Support**: Run `python app.py --mode server --host 0.0.0.0 --port 8000` to open and install the responsive PWA on any phone or tablet over Wi-Fi.
  - **Standalone Native Binaries & Containers**: Includes `scripts/build_executable.py` (PyInstaller builder for Windows `.exe`, macOS `.app`, Linux binary), `Dockerfile`, `run_windows.bat`, and `run_macos_linux.sh`.
- **3-OS CI Matrix**: `.github/workflows/verification.yml` tests every push and pull request across `ubuntu-latest`, `windows-latest`, and `macos-latest` on Python 3.11–3.13, plus checks for zero Streamlit imports, zero 1-byte stubs, and zero non-ASCII paths.
- **All Prior v2.0 Hardening Preserved**: Zero-`eval` AST parser, subprocess timeout sandbox, all 21 completed stubs, all 14 fixed legacy bugs, and leak-free headless OO plotting.
