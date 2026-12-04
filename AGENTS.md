# For AI assistants

If the person asks you to set up or update codelegate, follow [SETUP.md](SETUP.md) step by step and use [TROUBLESHOOTING.md](TROUBLESHOOTING.md) when a check fails.

If you are changing the code:
- The server is `supabase/functions/codelegate/` (Deno; run `deno check index.ts` there). Keep tool descriptions short: every connected agent loads them.
- The database is one file, `supabase/migrations/20261202000000_codelegate.sql`. Every statement must stay safe to rerun (`if not exists`, `or replace`, `add column if not exists`), and changes must be additive (no dropping or renaming what a running server uses), so the database can always be updated before the server without breaking it or losing data. Change that file; don't add new migration files.
- Versions: bump `SERVER_VERSION` in `tools.ts` on every release. When the server starts needing something new in the database, also bump `SCHEMA_VERSION` there and the number in `codelegate.schema_version()` in the database file; an install with an older database then gets a clear notice instead of failing.
- `skills/` is the source of every agent's standing rules. After editing it, run `node scripts/sync-skills.mjs` (CI checks this).

Testing a change, without touching anyone's real setup:
1. `scripts/db-test/run.sh` on any Postgres (CI runs it): fresh install, rerun, and upgrade from an older release keep data and give the same schema.
2. `scripts/db-test/e2e.sh` (CI runs it): the real server, run locally with Deno against a throwaway database, passes the whole smoke test except file sharing.
3. For file sharing and the real platform: deploy the new server as a second function, `codelegate-staging`, in a test project or alongside an existing install (it shares the database, so use only after step 1 passes), and run `CODELEGATE_URL=https://<ref>.supabase.co/functions/v1/codelegate-staging ADMIN_KEY=<admin key> node scripts/smoke-test.mjs`. It must print `ALL PASSED`; it works only with throwaway accounts and removes them.
4. Then deploy as `codelegate`, run the smoke test against it, and delete the staging function.
