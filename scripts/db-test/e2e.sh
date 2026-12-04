#!/usr/bin/env bash
# Runs the real server locally against a throwaway Postgres database and the full smoke test
# (except file sharing, which needs Supabase Storage). Touches no real project.
#   PGHOST=localhost PGUSER=postgres scripts/db-test/e2e.sh
# Needs psql, deno and node. Uses port 8000.
set -euo pipefail
cd "$(dirname "$0")/../.."
DB=cl_test_e2e
P="psql -v ON_ERROR_STOP=1 -q"
export PGOPTIONS='-c client_min_messages=warning'
$P -d postgres -c "drop database if exists $DB" -c "create database $DB"
$P -d $DB -f scripts/db-test/supabase-stub.sql -f supabase/migrations/20261202000000_codelegate.sql
$P -d $DB -c "create table storage.objects (id uuid, bucket_id text, name text, metadata jsonb)"
ADMIN=$($P -d $DB -tAc "select codelegate.add_agent('local-admin', 'admin', 'local test', true)")

if curl -s -o /dev/null localhost:8000; then echo "port 8000 is in use (an old server?); stop it first"; exit 1; fi
URL="postgres://${PGUSER:-postgres}${PGPASSWORD:+:$PGPASSWORD}@${PGHOST:-localhost}:${PGPORT:-5432}/$DB"
(cd supabase/functions/codelegate && SUPABASE_DB_URL="$URL" SUPABASE_URL=http://localhost:9 SUPABASE_SERVICE_ROLE_KEY=unused \
  deno run -A index.ts > /tmp/codelegate-e2e.log 2>&1) &
SERVER=$!
trap 'pkill -P $SERVER 2>/dev/null || true; kill $SERVER 2>/dev/null || true; pkill -f "deno run -A index.ts" 2>/dev/null || true' EXIT
for _ in $(seq 1 60); do curl -s -o /dev/null localhost:8000/codelegate && break; sleep 1; done

SKIP_FILES=1 CODELEGATE_URL=http://localhost:8000/codelegate ADMIN_KEY="$ADMIN" node scripts/smoke-test.mjs | grep -v '^PASS'
$P -d postgres -c "drop database $DB" 2>/dev/null || true
