from __future__ import annotations

from benchmarks.benchmark_numerical import run_numerical_benchmarks
from benchmarks.benchmark_symbolic import run_symbolic_benchmarks
from benchmarks.benchmark_visualization import run_visualization_benchmarks


def generate_benchmark_report() -> dict:
    """Aggregate symbolic, numerical, and visualization benchmark suites into a unified report."""
    rows = [
        *run_symbolic_benchmarks(),
        *run_numerical_benchmarks(),
        *run_visualization_benchmarks(),
    ]
    lines = ["| Suite | Benchmark Case | Elapsed (ms) | Metric |", "| :--- | :--- | ---: | :--- |"]
    for r in rows:
        lines.append(f"| {r['suite']} | {r['case']} | {r['elapsed_ms']:.3f} | {r['metric']} |")
    return {"rows": rows, "markdown": "\n".join(lines)}
