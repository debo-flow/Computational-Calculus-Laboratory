from __future__ import annotations

import argparse
import os
import socket
import sys
import threading
import webbrowser
from pathlib import Path

from lab_app.server import create_server


def _get_lan_ip() -> str:
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("8.8.8.8", 80))
            return s.getsockname()[0]
    except Exception:
        return "127.0.0.1"


def main(argv: list[str] | None = None) -> int:
    os.environ.setdefault("MPLBACKEND", "Agg")

    # Ensure repository root is importable when invoked directly as `python app.py`
    root = str(Path(__file__).resolve().parent.parent)
    if root not in sys.path:
        sys.path.insert(0, root)

    parser = argparse.ArgumentParser(
        description="Computational Calculus Laboratory — Cross-OS Native Desktop & PWA Launcher (Zero Streamlit)"
    )
    parser.add_argument(
        "--mode",
        choices=["auto", "desktop", "browser", "server"],
        default="auto",
        help="auto: native OS window if pywebview is installed, else system browser; server: headless LAN/mobile mode",
    )
    parser.add_argument(
        "--host", default="127.0.0.1", help="Bind host (use 0.0.0.0 to share with iOS/Android on Wi-Fi)"
    )
    parser.add_argument("--port", type=int, default=0, help="Port number (0 = auto-select free port)")
    parser.add_argument("--verbose", action="store_true", help="Print HTTP access logs")
    args = parser.parse_args(argv)

    port = args.port if args.port > 0 else (int(os.environ.get("PORT", "8000")) if args.mode == "server" else 0)
    server = create_server(host=args.host, port=port, verbose=args.verbose)
    bound_host, bound_port = server.server_address
    display_host = "127.0.0.1" if bound_host in ("0.0.0.0", "::", "") else bound_host  # noqa: S104
    url = f"http://{display_host}:{bound_port}"

    use_webview = False
    if args.mode in ("auto", "desktop"):
        try:
            import webview  # type: ignore[import-not-found]
            use_webview = True
        except ImportError:
            if args.mode == "desktop":
                print(
                    "Native desktop window requires optional `pywebview`.\n"
                    "Install it with:  pip install -e '.[desktop]'\n"
                    "Falling back to your system browser...",
                    file=sys.stderr,
                )

    if use_webview:
        import webview  # type: ignore[import-not-found]

        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        print(f"Computational Calculus Laboratory running natively at {url}")
        try:
            webview.create_window(
                "Computational Calculus Laboratory",
                url=url,
                width=1360,
                height=860,
                min_size=(880, 600),
            )
            webview.start()
        finally:
            server.shutdown()
            server.server_close()
        return 0

    print("=" * 64)
    print("  Computational Calculus Laboratory (Cross-OS Edition)")
    print(f"  Local URL : {url}")
    if bound_host == "0.0.0.0":  # noqa: S104
        print(f"  Mobile/LAN: http://{_get_lan_ip()}:{bound_port}  (open on iOS/Android)")
    print("  Press Ctrl+C to stop.")
    print("=" * 64)

    if args.mode in ("auto", "browser"):
        threading.Timer(0.35, lambda: webbrowser.open(url)).start()

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down cleanly...")
    finally:
        server.shutdown()
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
