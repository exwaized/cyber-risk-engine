"""
agents/web_research_agent.py — Tavily-powered real-time threat intelligence node.

Searches the live web for CVE advisories, threat actor profiles, breach reports,
and industry impact data relevant to the attack type and affected vendor.
Results are stored as web_intelligence in state and cited in downstream agents.
"""
from __future__ import annotations
import os
import structlog
from tavily import TavilyClient
from agents.state import AgentState

logger = structlog.get_logger(__name__)

_client: TavilyClient | None = None

def _get_client() -> TavilyClient:
    global _client
    if _client is None:
        api_key = os.environ.get("TAVILY_API_KEY", "")
        if not api_key:
            raise EnvironmentError("TAVILY_API_KEY is not set")
        _client = TavilyClient(api_key=api_key)
    return _client


# Attack-type → search query templates tuned for threat-intel retrieval
_QUERY_TEMPLATES: dict[str, list[str]] = {
    "ransomware": [
        "{vendor} ransomware attack impact 2024 2025",
        "ransomware supply chain financial losses industry report",
        "{attack_type} CVE exploits enterprise recovery cost",
    ],
    "supply_chain": [
        "{vendor} supply chain compromise third party breach",
        "software supply chain attack blast radius vendor dependency",
        "{attack_type} incident CISA advisory mitigation",
    ],
    "phishing": [
        "{vendor} phishing credential theft business email compromise",
        "spear phishing enterprise financial loss statistics 2024",
        "BEC fraud wire transfer average loss",
    ],
    "zero_day": [
        "{vendor} zero day vulnerability exploit 2024 2025",
        "zero day attack dwell time enterprise impact",
        "{attack_type} CVE CVSS critical patch advisory",
    ],
    "insider_threat": [
        "{vendor} insider threat data exfiltration case study",
        "malicious insider average financial damage detection time",
        "insider threat indicators data loss prevention",
    ],
}

_DEFAULT_QUERIES = [
    "{vendor} cyber incident breach financial impact",
    "{attack_type} attack enterprise recovery cost 2024",
    "cyber risk {attack_type} industry benchmark loss data",
]


def _build_queries(vendor_id: str, attack_type: str) -> list[str]:
    templates = _QUERY_TEMPLATES.get(attack_type.lower(), _DEFAULT_QUERIES)
    return [
        q.format(vendor=vendor_id, attack_type=attack_type)
        for q in templates
    ]


async def web_research_agent(state: AgentState) -> AgentState:
    """
    LangGraph node: fetches live threat intelligence via Tavily.

    Runs up to 3 targeted searches based on attack type, deduplicates results
    by URL, and stores them as web_intelligence in state for downstream agents.
    Fails gracefully — an empty result never blocks the pipeline.
    """
    vendor_id = state["affected_vendor_id"]
    attack_type = state["attack_type"]
    errors = list(state.get("errors", []))

    logger.info("web_research_agent.start", vendor=vendor_id, attack_type=attack_type)

    try:
        client = _get_client()
        queries = _build_queries(vendor_id, attack_type)

        seen_urls: set[str] = set()
        intelligence: list[dict] = []

        for query in queries:
            try:
                response = client.search(
                    query=query,
                    search_depth="advanced",
                    max_results=3,
                    include_answer=True,
                    include_raw_content=False,
                )

                # Tavily answer (synthesised summary) for this query
                answer = response.get("answer", "")

                for result in response.get("results", []):
                    url = result.get("url", "")
                    if url in seen_urls:
                        continue
                    seen_urls.add(url)

                    intelligence.append({
                        "query": query,
                        "title": result.get("title", ""),
                        "url": url,
                        "excerpt": result.get("content", "")[:500],
                        "score": round(result.get("score", 0.0), 4),
                        "tavily_answer": answer if not intelligence else "",  # attach once per query
                    })

                logger.debug(
                    "web_research_agent.query_complete",
                    query=query,
                    results=len(response.get("results", [])),
                )

            except Exception as query_exc:
                logger.warning("web_research_agent.query_failed", query=query, error=str(query_exc))
                errors.append(f"WebResearchAgent query '{query[:60]}': {query_exc}")

        # Sort by relevance score descending
        intelligence.sort(key=lambda x: x["score"], reverse=True)

        logger.info(
            "web_research_agent.complete",
            total_results=len(intelligence),
            queries_run=len(queries),
        )

        return {**state, "web_intelligence": intelligence, "errors": errors}

    except EnvironmentError as env_exc:
        logger.error("web_research_agent.no_key", error=str(env_exc))
        errors.append(f"WebResearchAgent: {env_exc} — skipping web research")
        return {**state, "web_intelligence": [], "errors": errors}

    except Exception as exc:
        logger.error("web_research_agent.error", error=str(exc))
        errors.append(f"WebResearchAgent: {exc}")
        return {**state, "web_intelligence": [], "errors": errors}
