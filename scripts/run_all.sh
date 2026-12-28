#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
if [[ -f "$ROOT/.env" ]]; then set -a; source "$ROOT/.env"; set +a; fi
MONGO_URI="${MONGO_URI:-mongodb://localhost:27017/?replicaSet=rs0}"
MONGOSH_BIN="${MONGOSH_BIN:-mongosh}"
NEO4J_SHELL_BIN="${NEO4J_SHELL_BIN:-cypher-shell}"
PYTHON_BIN="${PYTHON_BIN:-python3}"
NEO4J_USER="${NEO4J_USER:-neo4j}"
: "${NEO4J_PASSWORD:?Set NEO4J_PASSWORD in the ignored .env file}"
"$PYTHON_BIN" "$ROOT/scripts/generate_seed.py"
mongo_ready=0
for i in $(seq 1 60); do
  if "$MONGOSH_BIN" "$MONGO_URI" --quiet --eval 'db.runCommand({ping:1})' >/dev/null 2>&1; then mongo_ready=1; break; fi
  sleep 2
done
if [[ "$mongo_ready" != 1 ]]; then echo "MongoDB n'est pas disponible après 120 secondes" >&2; exit 1; fi
"$MONGOSH_BIN" "$MONGO_URI" --quiet --eval 'try { rs.status().ok } catch(e) { rs.initiate({_id:"rs0",members:[{_id:0,host:"127.0.0.1:27017"}]}) }' >/dev/null
mongo_ready=0
for i in $(seq 1 60); do
  if "$MONGOSH_BIN" "$MONGO_URI" --quiet --eval 'db.runCommand({ping:1})' >/dev/null 2>&1; then mongo_ready=1; break; fi
  sleep 2
done
if [[ "$mongo_ready" != 1 ]]; then echo "MongoDB replica set n'est pas prêt après 120 secondes" >&2; exit 1; fi
neo4j_ready=0
neo4j_ready_file="$ROOT/.neo4j_ready.cypher"
printf 'RETURN 1;\n' > "$neo4j_ready_file"
trap 'rm -f "$neo4j_ready_file"' EXIT
for i in $(seq 1 60); do
  if "$NEO4J_SHELL_BIN" -a "${NEO4J_URI:-bolt://localhost:7687}" -u "$NEO4J_USER" -p "$NEO4J_PASSWORD" -f "$neo4j_ready_file" >/dev/null 2>&1; then neo4j_ready=1; break; fi
  sleep 2
done
if [[ "$neo4j_ready" != 1 ]]; then echo "Neo4j n'est pas disponible après 120 secondes" >&2; exit 1; fi
rm -f "$neo4j_ready_file"
trap - EXIT
for f in 00_creation.js donnees_test.js requetes_metier.js; do "$MONGOSH_BIN" "$MONGO_URI" --file "$ROOT/scripts/mongo/$f"; done
for f in 01_schema.cypher 02_donnees.cypher 03_requetes.cypher; do "$NEO4J_SHELL_BIN" -a "${NEO4J_URI:-bolt://localhost:7687}" -u "$NEO4J_USER" -p "$NEO4J_PASSWORD" -f "$ROOT/scripts/neo4j/$f"; done
"$PYTHON_BIN" "$ROOT/scripts/verify_data.py"
