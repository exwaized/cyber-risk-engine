"""
evaluation/propagation_eval.py
Compares graph traversal output against manually labeled propagation chains.

Run: python -m evaluation.propagation_eval
"""
from __future__ import annotations
import asyncio
import json

# Manually labeled ground-truth chains (node_ids that MUST appear)
GROUND_TRUTH = {
    "vendor_acme_ransomware": {
        "vendor_id": "vendor_acme",
        "attack_type": "ransomware",
        "must_contain": ["app_erp", "app_payments", "app_analytics"],
        "must_not_contain": [],
    },
    "vendor_bolt_supply_chain": {
        "vendor_id": "vendor_bolt",
        "attack_type": "supply_chain",
        "must_contain": ["app_payments", "app_erp"],
        "must_not_contain": [],
    },
    "vendor_nexus_data_breach": {
        "vendor_id": "vendor_nexus",
        "attack_type": "data_breach",
        "must_contain": ["app_iam", "app_crm", "app_payments"],
        "must_not_contain": [],
    },
}


async def run():
    from api.schemas import QueryRequest
    from workflows.propagation_workflow import run_propagation_workflow

    results = []
    for scenario_name, spec in GROUND_TRUTH.items():
        print(f"\nScenario: {scenario_name}")
        request = QueryRequest(vendor_id=spec["vendor_id"], attack_type=spec["attack_type"])
        result = await run_propagation_workflow(request)
        returned_ids = {n.node_id for n in result.propagation_chain}

        hits = [nid for nid in spec["must_contain"] if nid in returned_ids]
        misses = [nid for nid in spec["must_contain"] if nid not in returned_ids]
        false_pos = [nid for nid in spec["must_not_contain"] if nid in returned_ids]

        recall = len(hits) / len(spec["must_contain"]) if spec["must_contain"] else 1.0

        print(f"  Returned {len(returned_ids)} nodes  |  Recall: {recall:.0%}")
        print(f"  Hits:   {hits}")
        if misses:
            print(f"  Misses: {misses}")

        results.append({
            "scenario": scenario_name,
            "returned_count": len(returned_ids),
            "recall": round(recall, 3),
            "hits": hits,
            "misses": misses,
            "false_positives": false_pos,
        })

    avg_recall = sum(r["recall"] for r in results) / len(results)
    report = {"average_recall": round(avg_recall, 3), "scenarios": results}

    with open("evaluation/propagation_report.json", "w") as f:
        json.dump(report, f, indent=2)

    print(f"\nAverage recall: {avg_recall:.1%}")
    print("Report saved: evaluation/propagation_report.json")


if __name__ == "__main__":
    asyncio.run(run())
