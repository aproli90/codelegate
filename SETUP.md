# codelegate setup playbook (for AI assistants)

You are an AI assistant (Claude, Cursor, Codex, ChatGPT or similar) setting up codelegate for a person. They don't need to know Supabase or MCP. Read this whole file once before you start; it is written so you can finish without stopping to ask anything beyond Step 0.

## Ground rules

- **This repo is the source of truth.** Everything you deploy, paste or send comes from its files: the database file, the server files, the skills and the short texts in `skills/`. Read them from the repo; never retype them from memory or rewrite them. Where this playbook says "the text of `<file>`", send that file's exact contents.
- **Ask once.** Ask the Step 0 questions in one message, then work through the steps without asking again. Use the defaults below for anything the person didn't specify, and say which defaults you used in your plan.
- **You do what you can; the person does only what needs them:** signing in, clicking in their apps, pasting a secret. Mark those steps clearly and give them exact text, with every value (URL, Bot name) already filled in, so they copy without editing.
- **Check every step** with the check given. At a failure, look up the symptom in [TROUBLESHOOTING.md](TROUBLESHOOTING.md), apply the fix, and check again. Ask the person only if the fix needs them.
- **Secrets.** A connector URL contains a key and works like a password. Show each one only to the person, never put it in a file, a repo or a shared page. If the person pastes a webhook key into the chat, use it once and tell them it is now in this chat's history.
- Keep a checklist the person can see (your task list, or a short list in your replies).

### Defaults

| Item | Default |
|---|---|
| Supabase project | A new free project named `codelegate`, used only for this, in the region nearest the person |
| Account names | `claude-main`, `grok-main`, `chatgpt-main`, `claude-code-main`, `cursor-main`, `codex-main`, and `setup` for the admin key. With two accounts of one kind, add `-2` |
| Wake-ups | GrokBot: only tasks marked urgent wake the main Bot (wake mode `urgent`), if the person wants wake-ups. Everyone else: tasks wait until the person checks |

## Step 0: Ask, in one message

1. **Which agents should share work?** Claude (claude.ai, desktop or mobile), GrokBot, ChatGPT, Claude Code, Cursor, Codex, other. One account each unless you have more.
2. **GrokBot only:** the exact name of your main Bot (the one that takes tasks from the other agents), and whether it should start on urgent tasks by itself. That needs you to copy one key from GrokBot once.
3. **Supabase:** do you already have a Supabase account? I'll create a new free project for codelegate unless you'd rather use an existing one.

Then show the plan in two or three lines (agents, account names, project) and start Step 1 in the same reply.

How you reach Supabase decides who does Steps 1 to 4. Work it out yourself; don't ask:
- **(a) You have a Supabase tool or connector:** you do Steps 1 to 4.
- **(b) You can run a terminal with internet access:** you do them with the Supabase CLI and `psql`; the person runs `supabase login` and gives you the database connection string if needed.
- **(c) Neither:** the person clicks through the Supabase dashboard. Give one step at a time with exact clicks, and ask them to paste back only what you need (the project URL, the keys from Step 4).

## Step 1: Supabase project

- The free plan allows two active free projects per person. A project inside a paid organization is billed, so if their only organization is paid, create a new organization on the Free plan first.
- Create the project (a, b), or have the person create it (c): supabase.com → New project → name `codelegate`, a strong database password (they keep it), nearest region.
- **Check:** the project is healthy: status `ACTIVE_HEALTHY` in a tool, or no "setting up" banner on its dashboard. Note its ref (the `<ref>` in `https://<ref>.supabase.co`).

## Step 2: Database

Run the one file [`supabase/migrations/20261202000000_codelegate.sql`](supabase/migrations/20261202000000_codelegate.sql). It is safe to run again.

- (a) Supabase tool: apply it as a migration named `codelegate` (or execute it as SQL).
- (b) Terminal: `psql "<connection string>" -f supabase/migrations/20261202000000_codelegate.sql` (Dashboard → Connect gives the connection string).
- (c) Dashboard: SQL Editor → New query → paste the whole file → Run.

**Check:** `select count(*), min(wake_mode) from codelegate.participants;` returns `0` and an empty value without an error, and Storage shows a private bucket `codelegate-files`.

## Step 3: Server

Deploy the edge function `codelegate` from [`supabase/functions/codelegate/`](supabase/functions/codelegate/): six files, `index.ts`, `tools.ts`, `skills.ts`, `db.ts`, `storage.ts`, `deno.json`, with **JWT verification off** (the function checks its own keys).

- (a) Supabase tool: deploy function `codelegate` with all six files, entrypoint `index.ts`, import map `deno.json`, verify_jwt false.
- (b) Terminal: `supabase functions deploy codelegate --no-verify-jwt` from the repo root.
- (c) Dashboard: Edge Functions → Deploy a new function → Via editor → name `codelegate` → add the six files with the same names and contents → turn off "Verify JWT" → Deploy.

**Check:** `https://<ref>.supabase.co/functions/v1/codelegate` answers HTTP `401` with `Missing or invalid codelegate key`. A 404 means the name or deploy is wrong; a 401 without that message means JWT verification is still on.

## Step 4: One key per agent account

Run one SQL statement with a line for the admin key and one per account from Step 0, for example:

```sql
select 'setup' as account, codelegate.add_agent('setup', 'admin', 'setup and maintenance', true) as key
union all select 'claude-main', codelegate.add_agent('claude-main', 'claude', 'Claude')
union all select 'grok-main',   codelegate.add_agent('grok-main', 'grok', 'GrokBot')
union all select 'chatgpt-main', codelegate.add_agent('chatgpt-main', 'chatgpt', 'ChatGPT');
```

The second value is the agent type (`claude`, `grok`, `chatgpt`, `cursor`, `codex`...); handoffs are addressed to it. Claude Code uses type `claude` with its own account name. In (c), the person runs this in the SQL Editor and pastes the result back to you.

Each key gives a connector URL: `https://<ref>.supabase.co/functions/v1/codelegate/<key>`. The admin (`setup`) URL is for maintenance through an assistant the person trusts; it doesn't need to stay connected anywhere.

**Check (if you can run Node with internet access):** `CODELEGATE_URL=https://<ref>.supabase.co/functions/v1/codelegate ADMIN_KEY=<admin key> node scripts/smoke-test.mjs` prints `ALL PASSED`. It creates throwaway accounts, exercises every tool and removes what it made.

## Step 5: Connect each agent

Every agent needs two things, or it uses codelegate only when the person types "codelegate":
1. **The connector**, with that account's URL.
2. **A standing trigger**: something the app applies to every chat (a skill, custom instructions, a rules file, a shared fact). The connector's own instructions are not enough, because an app reads them only after it has decided to use the connector.

Send the person **one card per agent, all in one message**, built from the cards below with their URL and Bot name filled in. Each card ends with a check they can run themselves. Ask them to tell you when each check passes, or what they saw if it didn't.

The check is the same in every agent: in a **new** chat, without naming codelegate, say **"catch up"**. The agent should call codelegate and report what other agents did (at first: nothing yet). If it answers from its own memory instead, the standing trigger is missing.

### Claude (claude.ai, desktop, mobile)

> **Claude**, on claude.ai or the desktop app:
> 1. Customize → Connectors → **+** → Add custom connector. Name `codelegate`, URL `<claude-main URL>`. Leave the advanced (OAuth) fields empty → Add.
> 2. In a new chat, send: **Install your codelegate skill.** Claude fetches the skill from your codelegate server and shows a card; save it.
> 3. Check: in another new chat, say **catch up**.

If Claude shows no card in step 2, skills may be off: Settings → Capabilities → turn on Skills, and try again. Or add [`skills/claude/SKILL.md`](skills/claude/SKILL.md) under Customize → Skills. Custom connectors depend on the Claude plan; on Team or Enterprise an owner may need to allow them.

### GrokBot

Connectors are account-wide: added once, every Bot on the account can use it, including Bots created earlier or later. The skill goes on the main Bot only; the shared fact teaches every Bot the three commands.

> **GrokBot**, in your **<main Bot name>** Bot:
> 1. Send: **Add a custom MCP server (a custom server, not a catalog connector) named codelegate, no authentication, with this URL: `<grok-main URL>`**. Approve it if asked.
> 2. Send: **Install your codelegate skill. Then:** followed by the text of [`skills/grok-bot/SHARED-FACT.md`](skills/grok-bot/SHARED-FACT.md).
> 3. Check: say **catch up** here, and in one other Bot.
> 4. Optional, to skip approval prompts: Settings → Permissions → App permissions → codelegate → let its tools run without asking. (They only read and write your own codelegate records.)

Only Bots with the skill save findings and decisions without being asked. Every Bot understands "log it", "catch up" and "check codelegate tasks" through the shared fact. To make another Bot save on its own too, send it "Install your codelegate skill".

**Urgent wake-ups**, if the person wanted them in Step 0. Add this to the GrokBot card:

> 5. In the same Bot, send: **Create this routine, exactly as written:** followed by the text of [`skills/grok-bot/ROUTINE.md`](skills/grok-bot/ROUTINE.md), **and show me its webhook URL, not its key.**
> 6. Open that routine's panel in GrokBot, copy its **webhook key**, and paste the URL and key here. (The Bot cannot read its own key.)

Then register it: `select codelegate.set_wake('grok-main', '<main Bot name>', '<webhook URL>', '<webhook key>', true);` (`true` makes it the default Bot). Urgent tasks for a Bot without its own routine wake this main Bot, which hands them over, so other Bots need no routine; one that gets urgent tasks often can have its own (optional, same steps in that Bot, with `false`), or the `admin` tool with action `set_wake`. Use the Bot's exact name: tasks whose `owner` matches it wake it. For wake mode `always` or `never` instead of `urgent`: `update codelegate.participants set wake_mode = '<mode>' where name = 'grok-main';`. **Check:** the Bot's `status` reply lists the Bot under Agents with "woken for urgent tasks".

### ChatGPT

> **ChatGPT**, on chatgpt.com (the mobile app has no settings for this):
> 1. Settings → **Plugins** (on some accounts **Apps** or **Connectors**) → add a custom MCP server. Name `codelegate`, URL `<chatgpt-main URL>`, authentication **none**. If there is no option to add a custom server, turn on **Developer mode** under that page's advanced settings first.
> 2. Settings → Personalization → **Custom instructions**: add this (keep anything already there):
>    *the text of [`skills/chatgpt/CUSTOM-INSTRUCTIONS.md`](skills/chatgpt/CUSTOM-INSTRUCTIONS.md)*
> 3. Check: in a new chat, say **catch up**. If ChatGPT asks to switch codelegate on for the chat, or to confirm a call, allow it.

Custom instructions are the standing trigger because "remember this" does not last when ChatGPT's memory is off (tested 4 Dec 2026). ChatGPT can't be woken from outside, so tasks for it wait until the person says "check codelegate tasks" there. Images and files it makes go back through codelegate: ChatGPT passes the file itself to the `files` tool (codelegate asks ChatGPT for files this way).

### Claude Code

`claude mcp add --transport http --scope user codelegate <claude-code-main URL>`, then copy [`skills/claude/SKILL.md`](skills/claude/SKILL.md) to `~/.claude/skills/codelegate/SKILL.md`. **Check:** `/mcp` lists codelegate as connected; then "catch up" in a new session.

### Cursor

Settings → MCP → Add new MCP server, type HTTP, URL `<cursor-main URL>` (or `{"mcpServers":{"codelegate":{"url":"<URL>"}}}` in `.cursor/mcp.json`). Standing trigger: create `.cursor/rules/codelegate.mdc` with the front matter `---`, `alwaysApply: true`, `---`, followed by the part of [`skills/any-agent/INSTRUCTIONS.md`](skills/any-agent/INSTRUCTIONS.md) below its `---` line, with `<me>` replaced by "Cursor". **Check:** codelegate shows green with 7 tools; then "catch up" in a new chat.

### Codex and other MCP clients

Add the URL as a remote (HTTP) MCP server; a client that supports only local servers can run `npx -y mcp-remote <URL>`. Standing trigger: the part of [`skills/any-agent/INSTRUCTIONS.md`](skills/any-agent/INSTRUCTIONS.md) below its `---` line in the agent's standing instructions (Codex: `~/.codex/AGENTS.md`). Where that box is small, use the text of [`skills/chatgpt/CUSTOM-INSTRUCTIONS.md`](skills/chatgpt/CUSTOM-INSTRUCTIONS.md). **Check:** "catch up" in a new chat.

## Step 6: Round trip

Give the person these three messages, in order, with the agent names filled in. Agent A and B are two of their agents, for example Claude and GrokBot.

1. In agent A: **Log this on codelegate workstream setup-test: we use codelegate for handoffs. Then hand <agent B> a task there: reply with today's date and where you checked it.** Check: A confirms a save and a task id.
2. In agent B: **check codelegate tasks**. Check: B completes the task and says what it checked.
3. In agent A: **catch up on setup-test**. Check: A reports B's result.

If wake-ups are set up, also have A send an urgent task to the main Bot. That Bot should post "New task from …" within a minute. Then delete the test with the admin key: `admin` action `delete_workstream`, workstream `setup-test`.

## Step 7: Finish

Tell the person, briefly:
- which agents and Bots are connected, and which Bot wakes for urgent tasks;
- the everyday phrases: **log it**, **catch up** (or **catch up on <topic>**), **check codelegate tasks**, **hand this to <agent>** (add "urgent" to wake it now);
- their connector URLs work like passwords; a leaked one is replaced with `admin` → `rotate_key`;
- free Supabase projects pause after about a week without activity; any agent call counts, and a paused project can be restored from the dashboard;
- how to update (below).

Report anything you could not finish, and why.

## Updating codelegate

The repo is the source of truth; an update brings an install back in line with it. An assistant with Supabase access does steps 1 to 3; the person does step 4. Keep this order: each step works with the one before it, so nothing breaks in between and no data is lost.

1. **Compare versions.** Any agent's `status` reply starts with "codelegate server X, database Y". The repo's versions are `SERVER_VERSION` and `SCHEMA_VERSION` in `supabase/functions/codelegate/tools.ts`. If both match, there is nothing to do.
2. **Database first:** run the database file again (Step 2). It only adds what is missing and never deletes data, and the server already running keeps working with it.
3. **Then the server:** redeploy the function (Step 3). The skills ship inside the server (`skills.ts`, generated from `skills/` by `node scripts/sync-skills.mjs`), so the rules agents fetch always match the server's logic.
4. **Then the agents:** in each agent with a skill (Claude, Claude Code, the main GrokBot Bot), say **update your codelegate skill**. Cursor and Codex: "update your codelegate instructions". Resend the short texts (GrokBot's shared fact, ChatGPT's custom instructions) only if their files in `skills/` changed.

If the server is ever newer than the database (step 3 done without step 2), every codelegate reply says "codelegate needs a database update" until the database file is run again. Agents pass that on to the person.

From a fork, the **Deploy to Supabase** GitHub workflow does steps 2 and 3.
