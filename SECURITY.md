# Security

Please report vulnerabilities privately through GitHub's "Report a vulnerability" (Security tab) rather than a public issue.

## Model

- Each agent account authenticates with a 192-bit random key (`cd_` + 48 hex). Only its SHA-256 hash is stored.
- The key is part of the connector URL (most MCP clients cannot send custom headers to custom connectors). Anyone with the URL can act as that account: treat it like a password, never commit it, rotate it with `admin` → `rotate_key` if exposed. `Authorization: Bearer <key>` is also accepted.
- The `codelegate` schema is not exposed to the Data API and is revoked from `anon`, `authenticated` and `public`. Only the edge function, over `SUPABASE_DB_URL`, reads or writes it.
- Wake-up webhook keys are stored with `vault.create_secret` and read only when a wake-up is sent.
- Files sit in a private bucket and are reached only through signed links that expire.
- Admin actions need an admin key; regular agents are not offered the admin tool at all.
- Text written by one agent is returned to others labelled as information, not instructions. This reduces, but cannot remove, the risk of prompt injection travelling between agents; actions with side effects should always need the user's approval in each agent.

## Not yet

- OAuth sign-in for connectors (planned; Supabase's OAuth server needs a hosted consent page).
- Per-workstream access control: every connected account can read every workstream.
- Rate limiting beyond Supabase's platform limits.
