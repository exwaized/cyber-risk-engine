# Cyber Risk Propagation Engine

LangGraph multi-agent system for enterprise cyber risk assessment — hybrid RAG retrieval, live web threat intelligence via Tavily, dependency blast-radius propagation, financial loss quantification, and insurance gap analysis, all orchestrated by a supervisor agent with human-in-the-loop escalation.

---

## Architecture

```
Query
  │
  ▼
Supervisor Agent (LangGraph hub)
  │   ┌─ intent classifier (GPT-4.1) → builds execution plan
  │   ├─ per-specialist output validation + retry (up to 2x)
  │   ├─ loop guard (MAX_ITERATIONS = 12)
  │   └─ blast-radius escalation → human-in-loop interrupt
  │
  ├──► Retrieval Agent
  │      └─ Hybrid RAG: pgvector (ANN) + BM25 → RRF fusion → cross-encoder rerank
  │
  ├──► Web Research Agent  ← Tavily
  │      └─ Live CVE advisories, breach reports, industry loss benchmarks
  │
  ├──► Dependency Propagation Agent
  │      └─ Neo4j graph traversal → blast radius + per-node downtime estimates
  │
  ├──► Cyber Risk Scoring Agent
  │      └─ FAIR-based scoring: severity, exploit likelihood, composite score
  │
  ├──► Financial Exposure Agent
  │      └─ P50/P90/P99 loss estimates across 5 categories (downtime, revenue,
  │         recovery, legal, regulatory)
  │
  ├──► Insurance Coverage Agent
  │      └─ Policy applicability, exclusion detection, coverage gap %
  │
  └──► Executive Reporting Agent
         └─ Board-level report with cited evidence and 5 prioritised actions
```

**Hub-and-spoke topology:** every specialist returns to the supervisor after execution. The supervisor validates output, retries on failure, and routes to the next specialist — no specialist ever calls another directly.

---

## RAG Pipeline

```
Document ingestion
  └─ chunker.py → embedder.py (text-embedding-3-large, batched async)
       └─ stored in PostgreSQL + pgvector (document_chunks table)

Query retrieval (retriever.py)
  ├─ Vector search:   pgvector ANN cosine similarity (top-20)
  ├─ Keyword search:  BM25Okapi over stored chunk texts (top-20)
  ├─ Fusion:          RRF (Reciprocal Rank Fusion) merges both ranked lists
  └─ Reranking:       cross-encoder/ms-marco-MiniLM-L-6-v2 → top-5 CitedChunks
```

---

## Web Research (Tavily)

The `web_research_agent` runs after document retrieval and before dependency propagation. It issues 3 targeted Tavily searches based on attack type (ransomware, supply chain, phishing, zero-day, insider threat), deduplicates results by URL, and surfaces:

- Known CVE advisories and exploit paths
- Industry-reported financial loss ranges
- Recovery time benchmarks
- Vendor-specific breach history (when available)

Results are stored as `web_intelligence` in shared state and cited in downstream risk scoring and the executive report.

---

## Agents

| Agent | Input from state | Output to state |
|---|---|---|
| `retrieval_agent` | query, vendor_id, attack_type | retrieved_docs, graph_context |
| `web_research_agent` | vendor_id, attack_type | web_intelligence |
| `dependency_propagation_agent` | graph_context, retrieved_docs | propagation_chain, blast_radius |
| `cyber_risk_scoring_agent` | propagation_chain, retrieved_docs | risk_scores |
| `financial_exposure_agent` | propagation_chain, risk_scores, financial_assumptions | financial_breakdown |
| `insurance_coverage_agent` | attack_type, financial_breakdown, retrieved_docs | coverage_analysis |
| `executive_reporting_agent` | all of the above | executive_report |
| `supervisor_agent` | full state | next_node, needed_specialists, confidence_scores |

---

## Quickstart

```bash
git clone https://github.com/exwaized/cyber-risk-engine
cd cyber-risk-engine
pip install -r requirements.txt

cp .env.example .env
# Fill in: OPENAI_API_KEY, TAVILY_API_KEY, POSTGRES_DSN, NEO4J_URI/USER/PASSWORD

# Start services (PostgreSQL + pgvector, Neo4j)
docker compose up -d postgres neo4j

# Ingest sample documents
python data_ingestion/ingest.py --source data/samples/

# Run the API
uvicorn api.main:app --port 8000

# Score a vendor attack
curl -X POST http://localhost:8000/query \
  -H "Content-Type: application/json" \
  -d '{
    "vendor_id": "acme-corp",
    "attack_type": "ransomware",
    "financial_assumptions": {
      "hourly_downtime_cost": 50000,
      "recovery_cost_multiplier": 2.5,
      "legal_penalty_rate": 0.02,
      "ransom_payment_estimate": 500000,
      "revenue_at_risk_per_hour": 75000
    }
  }'
```

---

## Stack

| Layer | Technology |
|---|---|
| Orchestration | LangGraph (hub-and-spoke supervisor, MemorySaver checkpoint) |
| LLM | OpenAI GPT-4.1 (structured JSON output throughout) |
| Embeddings | OpenAI text-embedding-3-large (3072-dim, batched async) |
| Vector store | PostgreSQL + pgvector (ANN cosine similarity) |
| Keyword search | BM25Okapi (rank-bm25) |
| Reranker | cross-encoder/ms-marco-MiniLM-L-6-v2 (sentence-transformers) |
| Web research | Tavily API (advanced search, up to 3 queries per run) |
| Graph DB | Neo4j (vendor dependency graph, blast-radius traversal) |
| API | FastAPI + uvicorn |
| Logging | structlog (structured JSON) |

---

## Project Structure

```
agents/
  supervisor_agent.py          # Hub: intent classification, routing, retry, escalation
  retrieval_agent.py           # Hybrid RAG + Neo4j graph context
  web_research_agent.py        # Tavily live threat intelligence
  dependency_propagation_agent.py
  cyber_risk_scoring_agent.py
  financial_exposure_agent.py
  insurance_coverage_agent.py
  executive_reporting_agent.py
  state.py                     # Shared AgentState TypedDict
  prompts.py                   # All LLM prompts as named constants

rag/
  retriever.py                 # Hybrid BM25 + pgvector + RRF + cross-encoder rerank
  embedder.py                  # text-embedding-3-large, batched async
  chunker.py                   # Document chunking
  ingestor.py                  # Ingestion pipeline

workflows/
  propagation_workflow.py      # LangGraph StateGraph: nodes, edges, entry point

graph/
  queries.py                   # Neo4j vendor subgraph queries

api/
  main.py                      # FastAPI endpoints
  schemas.py                   # Pydantic request/response models

data_ingestion/                # Document ingestion scripts
data/samples/                  # Sample incident reports + insurance policies
evaluation/                    # RAG eval (RAGAS), agent output quality checks
```

---

## Environment Variables

```bash
# .env.example
OPENAI_API_KEY=sk-...
TAVILY_API_KEY=tvly-...
NEO4J_URI=bolt://neo4j:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=password123
POSTGRES_DSN=postgresql://postgres:password@postgres:5432/cyberrisk
LOG_LEVEL=INFO
```
