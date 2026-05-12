"""
evaluation/grounding_eval.py
LLM-as-judge: checks whether every material claim in the executive report
is grounded in the cited evidence. Measures hallucination rate.

Run: python -m evaluation.grounding_eval
"""
from __future__ import annotations
import asyncio
import json
import time
from openai import AsyncOpenAI

_client = AsyncOpenAI()
MODEL = "gpt-4.1"

JUDGE_SYSTEM = """You are an impartial fact-checker. You will be given:
1. A claim extracted from an AI-generated report
2. A set of source excerpts the report cited

Your job: determine if the claim is SUPPORTED, PARTIALLY_SUPPORTED, or HALLUCINATED
based solely on the provided excerpts.

Respond with JSON: {"verdict": "SUPPORTED"|"PARTIALLY_SUPPORTED"|"HALLUCINATED", "reason": str}
"""

JUDGE_USER = """
CLAIM: {claim}

SOURCE EXCERPTS:
{excerpts}

Is this claim supported by the excerpts?
"""


async def judge_claim(claim: str, excerpts: list[str]) -> dict:
    excerpts_text = "\n\n".join(f"[{i+1}] {e}" for i, e in enumerate(excerpts))
    response = await _client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "system", "content": JUDGE_SYSTEM},
            {"role": "user", "content": JUDGE_USER.format(claim=claim, excerpts=excerpts_text)},
        ],
        response_format={"type": "json_object"},
        temperature=0,
    )
    return json.loads(response.choices[0].message.content)


def _extract_claims(exec_report: dict) -> list[str]:
    """Extract sentence-level claims from the executive report."""
    import re
    text = " ".join([
        exec_report.get("executive_summary", ""),
        exec_report.get("impact_analysis", ""),
        exec_report.get("financial_position", ""),
        exec_report.get("insurance_position", ""),
    ])
    sentences = re.split(r"(?<=[.!?])\s+", text)
    return [s.strip() for s in sentences if len(s.strip()) > 40]


async def run():
    from api.schemas import QueryRequest
    from workflows.propagation_workflow import run_propagation_workflow

    print("Running query to get report…")
    request = QueryRequest(vendor_id="vendor_acme", attack_type="ransomware")
    result = await run_propagation_workflow(request)

    if not result.executive_report:
        print("No executive report generated — skipping grounding eval")
        return

    claims = _extract_claims(result.executive_report.model_dump())
    excerpts = [c.excerpt for c in result.citations]

    print(f"Evaluating {len(claims)} claims against {len(excerpts)} citations…")
    verdicts = []
    for claim in claims[:10]:  # cap at 10 to limit API calls
        t0 = time.perf_counter()
        verdict = await judge_claim(claim, excerpts)
        verdicts.append({"claim": claim, **verdict, "latency_s": round(time.perf_counter()-t0, 2)})
        print(f"  [{verdict['verdict']}] {claim[:80]}…")

    supported = sum(1 for v in verdicts if v["verdict"] == "SUPPORTED")
    partial   = sum(1 for v in verdicts if v["verdict"] == "PARTIALLY_SUPPORTED")
    halluc    = sum(1 for v in verdicts if v["verdict"] == "HALLUCINATED")
    total     = len(verdicts)

    report = {
        "total_claims": total,
        "supported": supported,
        "partially_supported": partial,
        "hallucinated": halluc,
        "hallucination_rate": round(halluc / total, 3) if total else 0,
        "grounding_rate": round(supported / total, 3) if total else 0,
        "verdicts": verdicts,
    }

    with open("evaluation/grounding_report.json", "w") as f:
        json.dump(report, f, indent=2)

    print(f"\nGrounding rate: {report['grounding_rate']:.1%}  |  Hallucination rate: {report['hallucination_rate']:.1%}")
    print("Report saved: evaluation/grounding_report.json")


if __name__ == "__main__":
    asyncio.run(run())
