#!/usr/bin/env bash
# ingest_samples.sh
# Ingests all sample documents into the RAG pipeline.
# Run AFTER docker compose up and Neo4j seed.
# Usage: bash ingest_samples.sh

API="${API_URL:-http://localhost:8000}"
echo "Ingesting sample documents into $API..."

ingest_file() {
  local file="$1"
  local doc_type="$2"
  local source_name="$3"
  local vendor="$4"

  if [ ! -f "$file" ]; then
    echo "  [SKIP] $file not found"
    return
  fi

  local b64
  b64=$(base64 -w0 "$file" 2>/dev/null || base64 "$file")  # Linux / macOS

  local payload
  payload=$(printf '{"document_type":"%s","file_base64":"%s","metadata":{"source_name":"%s","vendor_name":"%s"}}' \
    "$doc_type" "$b64" "$source_name" "$vendor")

  local result
  result=$(curl -s -X POST "$API/api/v1/ingest" \
    -H "Content-Type: application/json" \
    -d "$payload")

  echo "  [OK] $source_name → $(echo "$result" | python3 -c 'import sys,json; d=json.load(sys.stdin); print(f"{d[\"chunks_created\"]} chunks")')"
}

echo ""
echo "── Incident Reports ──────────────────────────"
ingest_file "data/samples/incident_reports/acme_ransomware_2024.txt" \
  "incident_report" "ACME Ransomware 2024" "vendor_acme"

ingest_file "data/samples/incident_reports/bolt_supply_chain_2024.txt" \
  "incident_report" "Bolt Supply Chain 2024" "vendor_bolt"

ingest_file "data/samples/incident_reports/nexus_identity_breach_2024.txt" \
  "incident_report" "Nexus Identity Breach 2024" "vendor_nexus"

echo ""
echo "── Insurance Policies ────────────────────────"
ingest_file "data/samples/insurance_policy_AIG.txt" \
  "insurance_policy" "AIG Cyber Policy 2024" "vendor_acme"

ingest_file "data/samples/insurance_policy_Chubb.txt" \
  "insurance_policy" "Chubb Ransomware Policy 2024" "vendor_bolt"

echo ""
echo "── Done. Check http://localhost:8000/api/v1/health for status."
