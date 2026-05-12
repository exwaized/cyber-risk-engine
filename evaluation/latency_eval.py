"""
evaluation/latency_eval.py - Measures per-step and end-to-end latency.
evaluation/financial_eval.py - Checks P50 variance across identical runs.
Run: python -m evaluation.latency_eval
"""
from __future__ import annotations
import asyncio
import json
import time
import statistics


# ── Latency Eval ─────────────────────────────────────────────────────────────

async def run_latency():
    from api.schemas import QueryRequest
    from workflows.propagation_workflow import run_propagation_workflow

    request = QueryRequest(vendor_id="vendor_acme", attack_type="ransomware")
    timings = []

    print("Running 3 end-to-end workflow executions for latency...")
    for i in range(3):
        t0 = time.perf_counter()
        result = await run_propagation_workflow(request)
        elapsed = time.perf_counter() - t0
        timings.append(elapsed)
        print(f"  Run {i+1}: {elapsed:.2f}s")

    report = {
        "p50_s": round(statistics.median(timings), 2),
        "p95_s": round(sorted(timings)[min(len(timings)-1, int(len(timings)*0.95))], 2),
        "min_s": round(min(timings), 2),
        "max_s": round(max(timings), 2),
    }
    with open("evaluation/latency_report.json", "w") as f:
        json.dump(report, f, indent=2)
    print(f"\nP50 latency: {report['p50_s']}s")
    print("Report saved: evaluation/latency_report.json")


# ── Financial Consistency Eval ────────────────────────────────────────────────

async def run_financial_consistency():
    from api.schemas import QueryRequest
    from workflows.propagation_workflow import run_propagation_workflow

    request = QueryRequest(vendor_id="vendor_acme", attack_type="ransomware")
    p50s = []

    print("Running 5 identical queries to check P50 variance...")
    for i in range(5):
        result = await run_propagation_workflow(request)
        p50 = result.financial_breakdown.total_p50 if result.financial_breakdown else 0
        p50s.append(p50)
        print(f"  Run {i+1}: P50 = ${p50:,.0f}")

    if p50s and max(p50s) > 0:
        variance_pct = (max(p50s) - min(p50s)) / max(p50s) * 100
    else:
        variance_pct = 0

    report = {
        "p50_values": p50s,
        "variance_pct": round(variance_pct, 2),
        "pass": variance_pct < 5.0,
    }
    with open("evaluation/financial_report.json", "w") as f:
        json.dump(report, f, indent=2)
    status = "PASS" if report["pass"] else "FAIL"
    print(f"\nVariance: {variance_pct:.1f}%  [{status}] (threshold: <5%)")
    print("Report saved: evaluation/financial_report.json")


if __name__ == "__main__":
    import sys
    if "financial" in sys.argv:
        asyncio.run(run_financial_consistency())
    else:
        asyncio.run(run_latency())
