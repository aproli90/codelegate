#!/usr/bin/env bash
# Checks the database file on plain Postgres, without touching any real project:
#   1. a fresh install works and a second run changes nothing;
#   2. an install made from an older version of the file (a git ref, default the first
#      release) upgrades by running the current file, keeps its data, and ends up with
#      exactly the same schema as a fresh install.
# Needs psql/pg_dump and a server you can create databases on, e.g.
#   PGHOST=localhost PGUSER=postgres scripts/db-test/run.sh [old-git-ref]
set -euo pipefail
cd "$(dirname "$0")/../.."
FILE=supabase/migrations/20261202000000_codelegate.sql
OLD_REF=${1:-cf42776}
P="psql -v ON_ERROR_STOP=1 -q"
export PGOPTIONS='-c client_min_messages=warning'
fresh=cl_test_fresh; old=cl_test_upgrade
for db in $fresh $old; do $P -d postgres -c "drop database if exists $db" -c "create database $db"; $P -d $db -f scripts/db-test/supabase-stub.sql; done

$P -d $fresh -f $FILE
$P -d $fresh -f $FILE
echo "ok  fresh install, and a second run"

git show "$OLD_REF:$FILE" | $P -d $old
$P -d $old -c "select codelegate.add_agent('keep-me', 'claude')" -o /dev/null
$P -d $old -c "insert into codelegate.workstreams (slug, title) values ('keep-ws', 'Keep')"
$P -d $old -f $FILE
[ "$($P -d $old -tAc "select count(*) from codelegate.participants where name = 'keep-me'")" = 1 ] || { echo "FAIL data lost"; exit 1; }
[ "$($P -d $old -tAc "select count(*) from codelegate.workstreams where slug = 'keep-ws'")" = 1 ] || { echo "FAIL data lost"; exit 1; }
echo "ok  upgrade from $OLD_REF keeps its data"

dump() { pg_dump -s -n codelegate "$1" | grep -v -E '^--|^$|^\\(un)?restrict' | sort; }
diff <(dump $fresh) <(dump $old) >/dev/null || { echo "FAIL upgraded schema differs from a fresh install"; diff <(dump $fresh) <(dump $old) | head -20; exit 1; }
echo "ok  upgraded schema matches a fresh install"
v=$($P -d $fresh -tAc "select codelegate.schema_version()")
s=$(grep -oE 'SCHEMA_VERSION = [0-9]+' supabase/functions/codelegate/tools.ts | grep -oE '[0-9]+$')
[ "$v" = "$s" ] || { echo "FAIL database file says version $v, server expects $s"; exit 1; }
echo "ok  database version $v matches the server"
for db in $fresh $old; do $P -d postgres -c "drop database $db"; done
echo "DB TESTS PASSED"
