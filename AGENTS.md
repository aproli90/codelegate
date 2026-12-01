# For AI assistants

If the person asks you to set up codelegate, follow [SETUP.md](SETUP.md) step by step and use [TROUBLESHOOTING.md](TROUBLESHOOTING.md) when a check fails.

If you are changing the code: the server is `supabase/functions/codelegate/` (Deno; run `deno check index.ts` there), the schema is `supabase/migrations/`, and `scripts/smoke-test.mjs` must print `ALL PASSED` against a deployed test project before a change ships. Keep tool descriptions short: every connected agent loads them.
