# For AI assistants

If the person asks you to set up or update codelegate, follow [SETUP.md](SETUP.md) step by step and use [TROUBLESHOOTING.md](TROUBLESHOOTING.md) when a check fails.

If you are changing the code:
- The server is `supabase/functions/codelegate/` (Deno; run `deno check index.ts` there). Keep tool descriptions short: every connected agent loads them.
- The database is one file, `supabase/migrations/20261202000000_codelegate.sql`, and every statement in it must stay safe to rerun (`if not exists`, `or replace`, `add column if not exists`). Change that file; don't add new migration files.
- `skills/` is the source of every agent's standing rules. After editing it, run `node scripts/sync-skills.mjs` (CI checks this).
- `scripts/smoke-test.mjs` must print `ALL PASSED` against a deployed test project before a change ships.
