from __future__ import annotations

import multiprocessing as mp
import os
import sys
from collections.abc import Callable
from typing import Any


class ComputationTimeoutError(TimeoutError):
    """Raised when a symbolic or numerical calculation exceeds its wall-clock budget."""


def _worker(queue: mp.Queue, fn: Callable[..., Any], args: tuple, kwargs: dict) -> None:
    try:
        queue.put(("ok", fn(*args, **kwargs)))
    except Exception as exc:
        queue.put(("err", f"{type(exc).__name__}: {exc}"))


def run_with_timeout(fn: Callable[..., Any], *args: Any, timeout_s: float = 5.0, **kwargs: Any) -> Any:
    """Thread-safe subprocess timeout guard compatible with Streamlit worker threads."""
    main_mod = sys.modules.get("__main__")
    has_main_file = bool(getattr(main_mod, "__file__", None))
    start_method = "spawn" if (os.name == "nt" or has_main_file) else "fork"
    ctx = mp.get_context(start_method)
    queue: mp.Queue = ctx.Queue(maxsize=1)
    proc = ctx.Process(target=_worker, args=(queue, fn, args, kwargs), daemon=True)
    proc.start()
    proc.join(timeout=timeout_s)
    if proc.is_alive():
        proc.terminate()
        proc.join(timeout=1.0)
        raise ComputationTimeoutError(f"Computation timed out after {timeout_s:.1f}s.")
    if queue.empty():
        raise RuntimeError("Worker exited without returning a result.")
    status, payload = queue.get_nowait()
    if status == "err":
        raise RuntimeError(payload)
    return payload
