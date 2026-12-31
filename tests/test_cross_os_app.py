from __future__ import annotations

import base64
import json
import threading
import urllib.error
import urllib.request

import matplotlib.pyplot as plt
import pytest

from lab_app.server import create_server


def _http_json(url: str, payload: dict | None = None) -> tuple[int, dict]:
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    headers = {"Content-Type": "application/json"} if data is not None else {}
    req = urllib.request.Request(url, data=data, headers=headers, method="POST" if data is not None else "GET")
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        return exc.code, json.loads(exc.read().decode("utf-8"))


def _assert_valid_png_data_uri(uri: str | None) -> None:
    assert uri is not None and uri.startswith("data:image/png;base64,")
    raw = base64.b64decode(uri.split(",", 1)[1])
    assert raw[:8] == b"\x89PNG\r\n\x1a\n"
    assert len(raw) > 1000


@pytest.mark.api
def test_cross_os_server_all_endpoints_static_and_security():
    before_figs = len(plt.get_fignums())
    srv = create_server(host="127.0.0.1", port=0)
    _, port = srv.server_address
    base = f"http://127.0.0.1:{port}"
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()

    try:
        # 1. Static SPA/PWA assets
        for path, marker in [
            ("/", b"Computational Calculus Laboratory"),
            ("/styles.css", b"--accent"),
            ("/app.js", b"/api/limits"),
            ("/manifest.json", b"CalcLab"),
            ("/sw.js", b"CACHE_NAME"),
            ("/icon.svg", b"<svg"),
        ]:
            with urllib.request.urlopen(base + path, timeout=5) as resp:
                assert resp.status == 200
                assert marker in resp.read()

        # 2. Path traversal blocked
        try:
            urllib.request.urlopen(base + "/../pyproject.toml", timeout=5)
            pytest.fail("Path traversal should have returned 404")
        except urllib.error.HTTPError as exc:
            assert exc.code == 404

        # 3. Health check
        code, health = _http_json(f"{base}/api/health")
        assert code == 200 and health["status"] == "ok"

        # 4. Limits
        code, lim = _http_json(f"{base}/api/limits", {"expression": "sin(x)/x", "point": "0"})
        assert code == 200 and lim["classification"] == "removable" and lim["two_sided_limit"] == "1"
        _assert_valid_png_data_uri(lim["plot"])

        # 5. Differentiation
        code, diff = _http_json(f"{base}/api/differentiation", {"expression": "x^3 - 3*x"})
        assert code == 200 and len(diff["critical_points"]) == 2
        _assert_valid_png_data_uri(diff["plot"])

        # 6. Integration (divergent + Cauchy PV)
        code, integ = _http_json(f"{base}/api/integration", {"expression": "1/x^2", "a": "-1", "b": "1"})
        assert code == 200 and integ["convergent"] is False
        code, pv = _http_json(f"{base}/api/integration", {"expression": "1/x", "a": "-1", "b": "1", "cauchy_pv": True})
        assert code == 200 and pv["convergent"] is True and pv["value"] == "0"

        # 7. Taylor & Series
        code, tay = _http_json(
            f"{base}/api/taylor", {"expression": "sin(x)", "center": 0, "order": 5, "eval_point": 0.5}
        )
        assert code == 200 and tay["bound_holds"] is True
        _assert_valid_png_data_uri(tay["plot"])

        code, ser = _http_json(f"{base}/api/series", {"term": "(-1)^(n+1)/n", "start": 1})
        assert code == 200 and ser["classification"] == "conditionally_convergent"
        _assert_valid_png_data_uri(ser["plot"])

        # 8. Multivariable (scalar, vector, Frenet)
        code, mv1 = _http_json(f"{base}/api/multivariable", {"mode": "scalar", "expression": "x^2*y + sin(y)"})
        assert code == 200 and mv1["mode"] == "scalar"
        code, mv2 = _http_json(f"{base}/api/multivariable", {"mode": "vector", "fx": "-y", "fy": "x", "fz": "z^2"})
        assert code == 200 and mv2["curl"] == ["0", "0", "2"]
        code, mv3 = _http_json(
            f"{base}/api/multivariable", {"mode": "frenet", "rx": "cos(t)", "ry": "sin(t)", "rz": "t"}
        )
        assert code == 200 and mv3["curvature"] == "1/2" and mv3["torsion"] == "1/2"

        # 9. ODE (stiff Radau + custom IVP)
        code, ode1 = _http_json(f"{base}/api/ode", {"mode": "stiff_benchmark", "lambda": 500, "stiff": True})
        assert code == 200 and ode1["solver"] == "Radau" and ode1["nfev"] < 200
        _assert_valid_png_data_uri(ode1["plot"])

        code, ode2 = _http_json(
            f"{base}/api/ode", {"mode": "custom", "rhs": "-2*y + sin(t)", "y0": 1, "t0": 0, "t1": 4}
        )
        assert code == 200 and ode2["steps"] > 5
        _assert_valid_png_data_uri(ode2["plot"])

        # 10. Tensor & Variations
        code, tg = _http_json(f"{base}/api/tensor", {"preset": "sphere"})
        assert code == 200 and tg["metric_compatible"] is True and tg["ricci_scalar"] == "2/a**2"

        code, var = _http_json(f"{base}/api/variations", {"preset": "natural_bvp"})
        assert code == 200 and var["latex_solution"] is not None

        # 11. Numerical (Chebyshev + Stability)
        code, cheb = _http_json(f"{base}/api/numerical", {"mode": "chebyshev", "degree": 12})
        assert code == 200 and cheb["chebyshev_max_error"] < 0.1
        _assert_valid_png_data_uri(cheb["plot"])

        code, stab = _http_json(
            f"{base}/api/numerical", {"mode": "stability", "method": "euler", "h": 0.25, "lambda": -10}
        )
        assert code == 200 and stab["stable"] is False
        _assert_valid_png_data_uri(stab["plot"])

        # 12. Verification & Benchmarks
        code, ver = _http_json(f"{base}/api/verification")
        assert code == 200 and ver["all_passed"] is True and len(ver["benchmarks"]) >= 5

        # 13. Security RCE & DoS payloads cleanly rejected with HTTP 400
        for bad_expr in ["__import__('os').system('id')", "9**9**9", "eval('1+1')"]:
            code, err = _http_json(f"{base}/api/limits", {"expression": bad_expr, "point": "0"})
            assert code == 400 and "error" in err
    finally:
        srv.shutdown()
        srv.server_close()

    # Zero pyplot figure leaks across entire server session
    assert len(plt.get_fignums()) == before_figs
