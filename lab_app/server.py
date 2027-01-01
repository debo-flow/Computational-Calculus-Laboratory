from __future__ import annotations

import json
import mimetypes
import sys
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from calculus.symbolic.safe_parser import ExpressionSecurityError
from lab_app.api_handlers import API_ROUTES, handle_health, handle_verification

STATIC_DIR = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent)) / "lab_app" / "static"
MAX_BODY_BYTES = 65_536


class CalculusRequestHandler(BaseHTTPRequestHandler):
    """Thread-safe HTTP handler serving the cross-OS SPA/PWA frontend and JSON calculus API."""

    server_version = "CalcLabCrossOS/3.0"

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        # Suppress noisy per-request stderr logs unless verbose mode is enabled
        if getattr(self.server, "verbose", False):
            super().log_message(format, *args)

    def _send_json(self, status: int, data: dict[str, Any]) -> None:
        raw = json.dumps(data, allow_nan=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(raw)

    def _send_static(self, rel_path: str) -> None:
        clean = "index.html" if rel_path in ("", "/") else rel_path.lstrip("/")
        candidate = (STATIC_DIR / clean).resolve()
        if not str(candidate).startswith(str(STATIC_DIR.resolve())) or not candidate.is_file():
            self._send_json(HTTPStatus.NOT_FOUND, {"error": f"Resource not found: {rel_path}"})
            return

        mime, _ = mimetypes.guess_type(str(candidate))
        if candidate.suffix == ".json":
            mime = "application/manifest+json"
        elif candidate.suffix == ".js":
            mime = "application/javascript; charset=utf-8"
        elif candidate.suffix == ".svg":
            mime = "image/svg+xml"
        elif mime is None:
            mime = "application/octet-stream"
        elif mime.startswith("text/"):
            mime = f"{mime}; charset=utf-8"

        body = candidate.read_bytes()
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "SAMEORIGIN")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:  # noqa: N802
        path = urlparse(self.path).path
        if path == "/api/health":
            self._send_json(HTTPStatus.OK, handle_health())
            return
        if path == "/api/verification":
            try:
                self._send_json(HTTPStatus.OK, handle_verification())
            except Exception as exc:
                self._send_json(HTTPStatus.INTERNAL_SERVER_ERROR, {"error": str(exc)})
            return
        self._send_static(path)

    def do_POST(self) -> None:  # noqa: N802
        path = urlparse(self.path).path
        handler = API_ROUTES.get(path)
        if handler is None:
            self._send_json(HTTPStatus.NOT_FOUND, {"error": f"Unknown API endpoint: {path}"})
            return

        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Invalid Content-Length header."})
            return

        if length < 0 or length > MAX_BODY_BYTES:
            self._send_json(HTTPStatus.REQUEST_ENTITY_TOO_LARGE, {"error": f"Payload exceeds {MAX_BODY_BYTES} bytes."})
            return

        raw_body = self.rfile.read(length) if length > 0 else b"{}"
        try:
            payload = json.loads(raw_body.decode("utf-8"))
            if not isinstance(payload, dict):
                raise ValueError("JSON body must be an object.")
        except Exception as exc:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": f"Malformed JSON payload: {exc}"})
            return

        try:
            result = handler(payload)
            self._send_json(HTTPStatus.OK, result)
        except (ExpressionSecurityError, ValueError, TypeError) as exc:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
        except Exception as exc:
            self._send_json(HTTPStatus.INTERNAL_SERVER_ERROR, {"error": f"Computation failed: {exc}"})


def create_server(host: str = "127.0.0.1", port: int = 0, verbose: bool = False) -> ThreadingHTTPServer:
    """Create a configured ThreadingHTTPServer bound to host:port (port=0 picks an open OS port)."""
    srv = ThreadingHTTPServer((host, port), CalculusRequestHandler)
    srv.daemon_threads = True
    srv.verbose = verbose  # type: ignore[attr-defined]
    return srv
