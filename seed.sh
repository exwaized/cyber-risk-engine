#!/usr/bin/env bash
# seed.sh — Full project bootstrap after docker compose up
# Usage: bash seed.sh

set -e

echo ""
echo "╔══════════════════════════════════════════════════╗"
echo "║   AI Cyber Risk Engine — Full Setup              ║"
echo "╚══════════════════════════════════════════════════╝"
echo ""

# 1. Wait for Neo4j
echo "⏳ Waiting for Neo4j to be ready..."
for i in $(seq 1 30); do
  if curl -s http://localhost:7474 > /dev/null 2>&1; then
    echo "✅ Neo4j is up"
    break
  fi
  echo "   Attempt $i/30..."
  sleep 3
done

# 2. Seed Neo4j graph
echo ""
echo "🌱 Seeding Neo4j graph..."
docker compose exec -T neo4j cypher-shell \
  -u neo4j -p password123 \
  --file /dev/stdin < data/samples/neo4j_seed.cypher
echo "✅ Graph seeded"

# 3. Wait for API
echo ""
echo "⏳ Waiting for API..."
for i in $(seq 1 20); do
  if curl -s http://localhost:8000/api/v1/health > /dev/null 2>&1; then
    echo "✅ API is up"
    break
  fi
  sleep 2
done

# 4. Ingest sample documents
echo ""
echo "📄 Ingesting sample documents..."
bash ingest_samples.sh

echo ""
echo "╔══════════════════════════════════════════════════╗"
echo "║   Setup Complete!                                ║"
echo "║                                                  ║"
echo "║   Frontend  →  http://localhost:3000             ║"
echo "║   API Docs  →  http://localhost:8000/docs        ║"
echo "║   Neo4j     →  http://localhost:7474             ║"
echo "╚══════════════════════════════════════════════════╝"
