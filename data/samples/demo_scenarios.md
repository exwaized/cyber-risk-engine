# Demo Scenarios — AI Cyber Risk Propagation Engine

## Scenario 1: ACME Cloud Ransomware Attack (Primary Demo)

**Query:**
```json
{
  "vendor_id": "vendor_acme",
  "attack_type": "ransomware",
  "financial_assumptions": {
    "hourly_downtime_cost": 150000,
    "recovery_cost_multiplier": 2.5,
    "ransom_payment_estimate": 2300000,
    "revenue_at_risk_per_hour": 200000
  }
}
```

**Expected propagation chain:**
1. vendor_acme → app_erp (hop 1, prob: 0.95)
2. app_erp → app_payments (hop 2, prob: 0.80)
3. app_erp → app_analytics (hop 2, prob: 0.72)
4. app_erp → app_supply (hop 2, prob: 0.68)
5. app_payments → app_iam (hop 3, prob: 0.60)
6. app_analytics → app_ml (hop 3, prob: 0.55)

**Expected financial exposure (P90):** $12M–$18M
**Expected insurance gap:** 40–60% uncovered (unpatched systems exclusion)

---

## Scenario 2: Bolt Payment Gateway Supply Chain Compromise

**Query:**
```json
{
  "vendor_id": "vendor_bolt",
  "attack_type": "supply_chain",
  "financial_assumptions": {
    "hourly_downtime_cost": 200000,
    "legal_penalty_rate": 0.04,
    "revenue_at_risk_per_hour": 300000
  }
}
```

**Expected propagation:** Payment processing → ERP → Finance BU → regulatory exposure (PCI-DSS)
**Key insight:** PCI-DSS penalties active; SEC disclosure obligation triggered
**Expected insurance gap:** Ransomware policy excludes supply chain attacks with this vector

---

## Scenario 3: Nexus Identity Provider Data Breach

**Query:**
```json
{
  "vendor_id": "vendor_nexus",
  "attack_type": "data_breach",
  "financial_assumptions": {
    "hourly_downtime_cost": 80000,
    "legal_penalty_rate": 0.04,
    "revenue_at_risk_per_hour": 120000
  }
}
```

**Expected propagation:** IAM breach → all apps using SSO (CRM, Payments, ERP)
**Key insight:** PII databases (db_customer, db_hr) exposed → GDPR notification required
**Expected financial exposure (P90):** $8M–$14M
**Coverage note:** Beazley E&O policy may apply; AIG cyber covers notification costs

---

## Running Scenarios

```bash
# Start all services
docker compose up -d

# Seed Neo4j graph
docker exec -i cyber-risk-engine-neo4j-1 cypher-shell -u neo4j -p password123 < data/samples/neo4j_seed.cypher

# Ingest sample documents
curl -X POST http://localhost:8000/api/v1/ingest \
  -H "Content-Type: application/json" \
  -d '{
    "document_type": "incident_report",
    "file_url": "file:///app/data/samples/incident_reports/acme_ransomware_2024.txt",
    "metadata": {"source_name": "ACME Ransomware 2024", "vendor_name": "vendor_acme"}
  }'

# Run Scenario 1
curl -X POST http://localhost:8000/api/v1/query \
  -H "Content-Type: application/json" \
  -d '{"vendor_id":"vendor_acme","attack_type":"ransomware"}'
```
