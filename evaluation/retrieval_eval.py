"""
evaluation/retrieval_eval.py - Measures retrieval precision@5 against labeled ground truth.
Run: python -m evaluation.retrieval_eval
"""
from __future__ import annotations
import asyncio
import json
import time

# Ground truth: query → expected source names that should appear in top-5
GROUND_TRUTH = [
    {
        "query": "ransomware attack ACME financial impact",
        "expected_sources": ["ACME Ransomware 2024"],
    },
    {
        "query": "insurance exclusion unpatched systems",
        "expected_sources": ["insurance_policy_AIG"],
    },
    {
        "query": "MITRE ATT&CK lateral movement techniques",
        "expected_sources": ["ACME Ransomware 2024"],
    },
]


async def run():
    from rag.retriever import HybridRetriever
    retriever = HybridRetriever()
    results = []

    for case in GROUND_TRUTH:
        t0 = time.perf_counter()
        docs = await retriever.retrieve(case["query"], top_k=5)
        latency = time.perf_counter() - t0
        returned_sources = [d.source_name for d in docs]
        hits = sum(1 for s in case["expected_sources"] if s in returned_sources)
        precision = hits / len(case["expected_sources"])
        results.append({
            "query": case["query"],
            "precision_at_5": precision,
            "returned_sources": returned_sources,
            "latency_s": round(latency, 3),
        })
        print(f"P@5={precision:.2f}  {case['query'][:60]}")

    avg_p5 = sum(r["precision_at_5"] for r in results) / len(results)
    report = {"average_precision_at_5": avg_p5, "cases": results}
    with open("evaluation/retrieval_report.json", "w") as f:
        json.dump(report, f, indent=2)
    print(f"\nAverage P@5: {avg_p5:.3f}")
    print("Report saved: evaluation/retrieval_report.json")


if __name__ == "__main__":
    asyncio.run(run())
