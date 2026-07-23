import asyncio
import os
os.environ["OPENAI_API_KEY"] = "sk-dummy"

from unittest.mock import AsyncMock, MagicMock
import json
import agents.supervisor_agent as sup_mod

# Mock the client — zero real API calls
mock_create = AsyncMock()
mock_create.return_value.choices = [
    MagicMock(message=MagicMock(content=json.dumps({
        "specialists": ["retrieve_documents", "propagate_dependencies"]
    })))
]
sup_mod._client = MagicMock()
sup_mod._client.chat.completions.create = mock_create

from agents.supervisor_agent import supervisor_agent, DEFAULT_SPECIALISTS

async def main():
    # Base state — iteration 0, focused query
    state = {
        "query": "blast radius only — which vendors are affected?",
        "affected_vendor_id": "acme",
        "attack_type": "ransomware",
        "financial_assumptions": {},
        "retrieved_docs": [], "graph_context": {},
        "propagation_chain": [], "blast_radius": 0,
        "risk_scores": {}, "financial_breakdown": None,
        "coverage_analysis": None, "executive_report": None,
        "errors": [], "needed_specialists": [],
        "completed_specialists": [], "confidence_scores": {},
        "retry_counts": {}, "iteration": 0,
        "requires_human_review": False,
        "supervisor_reasoning": "", "next_node": "",
    }

    result = await supervisor_agent(state)

    focused = len(result["needed_specialists"])
    full = len(DEFAULT_SPECIALISTS)
    reduction = round((1 - focused / full) * 100)

    print(f"\nFull pipeline:       {full} specialists")
    print(f"Focused query:       {focused} specialists")
    print(f"Reduction:           {reduction}%")
    print(f"Specialists invoked: {result['needed_specialists']}")

asyncio.run(main())