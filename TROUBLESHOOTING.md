# Troubleshooting

Find the symptom, apply the fix, then rerun the check from [SETUP.md](SETUP.md) for that step. Grouped by where it happens.

## Supabase account and project

| Symptom | Cause | Fix |
|---|---|---|
| Creating a project shows a monthly price | The organization is on a paid plan; every project in it is billed | Create a new organization on the Free plan and the project inside it |
| "You've reached the maximum number of free projects" | Two active free projects already exist across organizations where you are Owner or Admin | Pause or delete one, or use one of them (codelegate's schema does not clash with other tables) |
| An assistant's Supabase tool says "permission denied" / "You do not have permission" on the project | The Supabase connector was authorized for a different organization | Reconnect the Supabase connector and select the new organization (some clients allow only one at a time; switch back afterwards) |
| Project shows "Paused" / agents get connection errors after a quiet week | Free projects pause after about a week of low activity | Dashboard → the project → Restore. Using any agent tool counts as activity; a daily routine or scheduled task calling `status` keeps it awake |
| Project stuck in "Setting up" | Provisioning is still running | Wait a few minutes; if it fails, delete and recreate |

## Database (Step 2)

| Symptom | Cause | Fix |
|---|---|---|
| NOTICE lines such as `relation ... already exists, skipping` | The file ran before | Expected: the file is safe to rerun and only adds what is missing |
| `extension "pgcrypto" ... permission denied` | Very old project template | Dashboard → Database → Extensions → enable pgcrypto, rerun |
| `function vault.create_secret does not exist` | Vault not enabled | Dashboard → Database → Extensions → enable `supabase_vault` |
| `permission denied for table buckets` / bucket missing | Storage not ready on a new project | Wait a minute and rerun only the `insert into storage.buckets …` statement |
| Deleting test files with SQL fails: "Direct deletion from storage tables is not allowed" | Supabase blocks SQL deletes on storage | Use `admin` → `delete_workstream` (it uses the Storage API), or delete in Dashboard → Storage |
| `psql` asks for a password, or the connection string has `[YOUR-PASSWORD]` | The connection string needs the database password | Dashboard → Project Settings → Database → reset or copy the password |
| `column "wake_mode" does not exist` from the server | The database file was not run, or an old copy was | Run the current database file again (Step 2) |
| Replies say "codelegate needs a database update" | The server was updated but the database file was not run again | Run the current database file (Step 2). It keeps all data; the notice disappears on the next call |

## Server (Step 3)

| Symptom | Cause | Fix |
|---|---|---|
| 404 at `/functions/v1/codelegate` | Function not deployed, or deployed under another name | Deploy with the exact name `codelegate` |
| 401 with a Supabase JWT message instead of `Missing or invalid codelegate key` | "Verify JWT" is on | Redeploy with `--no-verify-jwt` / verify_jwt false / the dashboard toggle off. `supabase/config.toml` sets it for CLI deploys |
| Deploy error `Module not found` / import map errors | `deno.json` missing from the deploy, or import map not set | Deploy all six files and set the import map to `deno.json` |
| 500 / "worker boot error" | A file is missing or was pasted incompletely | Compare each file with the repo, redeploy; Dashboard → Edge Functions → codelegate → Logs shows the line |
| Errors mentioning `SUPABASE_DB_URL` | Function running outside Supabase (local serve without env) | Use `supabase functions serve` with the local stack, or test the deployed URL |
| `No service key available to the function` on file tools | The project exposes neither `SUPABASE_SERVICE_ROLE_KEY` nor `SUPABASE_SECRET_KEYS` to functions | Project Settings → API keys: make sure a secret/service key exists, then redeploy |
| "wall clock time limit" / 546 in logs | A request ran too long (usually a slow wake-up webhook) | Wake-ups time out after 8 s and are recorded; check the target URL. Free-plan limit is 150 s per worker |

## Keys and connector URLs (Step 4)

| Symptom | Cause | Fix |
|---|---|---|
| Every call returns `Missing or invalid codelegate key` | The URL lost part of the key, has a trailing character, or the key was rotated | The key is `cd_` + 48 hex characters at the end of the URL. Copy it again, or `admin` → `rotate_key` and update the agent |
| Worked before, now 401 | Account deactivated or key rotated | `admin` → `list` shows INACTIVE accounts; reactivate with SQL `update codelegate.participants set active = true where name = '…';` |
| `add_agent` fails with a check-constraint error | Name or agent type has capitals, spaces or other characters | Use lowercase letters, digits, `-` and `_` only |
| A key was pasted somewhere public | — | `admin` → `rotate_key` for that account, then update its connector |

## Connecting agents (Step 5)

| Symptom | Cause | Fix |
|---|---|---|
| Claude: "Couldn't connect" / connector shows an error | URL wrong, or OAuth fields filled in | Re-add with the exact URL and empty OAuth fields; test the URL in a browser (expect the 401 JSON) |
| Claude: custom connector option missing | Plan or organization setting | Check the Claude plan; on Team/Enterprise ask an owner to allow custom connectors |
| Claude: tools appear but the skill is not used | Skill missing, switched off or out of date | Customize → Skills: check `codelegate` is on; say "install your codelegate skill". Test with "catch up" in a new chat |
| Claude: "install your codelegate skill" shows no card | Skills are off for the account | Settings → Capabilities → turn on Skills; or add `skills/claude/SKILL.md` under Customize → Skills |
| Claude Code: `/mcp` shows failed | Wrong transport | Use `--transport http`; remove and re-add |
| Grok: "custom connectors are not available" | Plan without custom connectors, or a Business/Enterprise workspace where an admin must provision it | Check the Grok plan; ask the workspace admin |
| Grok: the server's URL "is not reachable" | Grok only reaches public URLs | The Supabase function URL is public; check for typos. Local servers need a tunnel |
| GrokBot added a catalog connector instead | Name matched something in the catalog | Say "custom server" explicitly and give the URL |
| An agent still shows old tools or a missing tool | The client cached the tool list | Refresh/reconnect the connector, or start a new chat |
| Several Bots answer as the same account | Expected: Bots on one Grok account share one key | Each Bot fills `by` with its own name; use `owner` to route tasks to a Bot |
| Cursor shows codelegate red | Transport or URL | Use the URL form (`"url": "…"`) in `.cursor/mcp.json`; restart Cursor |
| Cursor ignores the codelegate rule | The rule file has no `alwaysApply: true` front matter | Add it (SETUP Step 5, Cursor) |
| A client supports only local servers | No remote MCP support | Use `npx -y mcp-remote <connector URL>` as the server command |

## Wake-ups (urgent tasks)

| Symptom | Cause | Fix |
|---|---|---|
| Handoff says "Queued" even though it was urgent | `urgent` was not set, or no wake-up is registered for that agent | Ask the agent to mark it urgent; `status` lists wakeable Bots per account |
| "not woken (no wake-up set for that agent, or its wake-ups are off)" | No Bot registered for that account, or its wake mode is `never` | Register one with `set_wake` (Step 5, GrokBot), or change the mode with `set_mode` |
| "woke …/<main Bot> to hand it to <Bot> (no wake-up of its own)" | The task's owner Bot has no routine, so the main Bot was woken to pass it on | Expected. If the main Bot can't hand it over, it tells you to say "check codelegate tasks" in that Bot. A Bot that gets urgent tasks often can have its own routine (optional) |
| The wrong Bot woke | The task named no `owner`, so the default Bot woke | Name the owning Bot exactly; `admin` → `list` shows registered names. A woken Bot that finds the task belongs elsewhere forwards it |
| Wake result `HTTP 401` | Wrong or regenerated routine key | Copy the key again from the routine panel; `set_wake` again (it replaces the old one) |
| Wake result `HTTP 404` | Routine deleted or URL changed | Recreate the routine; `set_wake` with the new URL |
| GrokBot says it cannot pass the routine key | The Bot never sees its own routine key, by design | The person copies the key and runs `set_wake` in SQL or through an admin-connected assistant |
| The routine fires but the Bot does nothing | The routine's instruction is old, or the Bot has no skill (or an old one) | Have the Bot set its routine instruction to the text of `skills/grok-bot/ROUTINE.md`, and say "update your codelegate skill" there |
| Routine woke but the task was already claimed | Another account or Bot claimed it first | Expected; claims are exclusive. Unfinished claims return to the queue after 24 hours |

## Using it

- **An agent uses codelegate only when you say "codelegate"; "log it" goes to its own memory.** The standing trigger is missing (SETUP Step 5): the connector's own instructions only reach an app after it has decided to use the connector. Claude: "install your codelegate skill". GrokBot: send the main Bot the text of `skills/grok-bot/SHARED-FACT.md`. ChatGPT: paste `skills/chatgpt/CUSTOM-INSTRUCTIONS.md` into Custom instructions; "remember this" does not last if ChatGPT's memory is off.
- **"Ask ChatGPT to…" (or another agent) made the agent open that agent's website instead of handing the task over.** Its rules are older than server 1.2.0: say "update your codelegate skill" there. A handoff to an agent that can't be woken waits until you say "check codelegate tasks" in that agent.
- **ChatGPT finished a task but its images or files didn't come back.** Its codelegate tools are from before server 1.3.0, which added the `file` input: refresh or reconnect the codelegate app in ChatGPT's settings, start a new chat, and say "upload that image to codelegate". If ChatGPT says it can't attach the file, download it from ChatGPT and tell us (open an issue): it depends on ChatGPT's file passing.
- **ChatGPT has no Developer mode setting.** Newer accounts add custom MCP servers directly (Settings → Plugins, Apps or Connectors). Look for an option to add a custom server; developer mode is only needed where that option is hidden.
- **A GrokBot doesn't save findings unless told.** Expected for a Bot without the codelegate skill. Say "log it" (works in every Bot once the shared fact is saved), or send that Bot "install your codelegate skill".

| Symptom | Cause | Fix |
|---|---|---|
| "context must give the goal…" when handing off | Context under 80 characters | Write the goal, constraints, links, what is done and what "done" means |
| `"done" means everything relevant was checked…` | `not_checked` lists sources | Use `partial` or `needs_input`, or check those sources first |
| "Cannot claim" | Task is for another agent type or account, already claimed, or closed | `task` list shows what is yours |
| "Cannot correct" | Task still open, or it was addressed to another agent | Complete it first; only the receiving side corrects a result |
| An agent reported "nothing found" that was wrong | It answered from a place that could not see the work | Correct it with `task` correct; set `owner` on future handoffs so the right Bot answers |
| "checkpoint due" keeps appearing | The agent read a workstream 20+ minutes ago and saved nothing | Save a decision, artifact, question or status; any save clears it |
| `files` link: "has the upload arrived?" | `upload_url` was issued but nothing was PUT within 2 hours | Upload again with a new `upload_url` |
| Upload rejected as too large | Free plan caps files at 50 MB; base64 `upload` caps at about 2.5 MB | Use `upload_url` and curl; compress large files |
| Conversations feel heavier | Agents load ~1.4k tokens of tool definitions when they use codelegate | Keep the skill only on agents that share work; use smaller `brief` sizes; GrokBot connectors are account-wide, so remove the connector if no Bot needs it |
| Too many background runs | Wake mode `always`, or senders mark everything urgent | `admin` → `set_mode` `urgent` or `never` for that account; tell the sending agent to mark urgent only when you ask |
| Tasks sit for hours | Wake mode `never`, or nothing marked urgent | Expected: they wait until you talk to that agent. Use `urgent` (or `always`) for the accounts that should react on their own |
| "Queued; not woken (…wake-ups are off)" | The receiving account's wake mode is `never` | Change it with `set_mode`, or open a chat with that agent |
