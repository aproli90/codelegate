# codelegate setup playbook (for AI assistants)

You are an AI assistant (Claude, Cursor, Codex, ChatGPT or similar) helping a person set up codelegate. Follow this playbook step by step. The person is not expected to know Supabase or MCP.

## How to run this setup

- **Set expectations first.** Tell the person: setup takes about 30 minutes, often less; they will need a free Supabase account and the apps of the agents they want to connect; a few steps happen in their browser and only they can do them (signing in, pasting a secret, clicking an approval).
- **One step at a time.** Do or explain one step, then run its check before moving on. Never skip a check.
- **Stop at the first failure.** Look up the symptom in [TROUBLESHOOTING.md](TROUBLESHOOTING.md), try the fix, and if it still fails, tell the person exactly what you saw and what you need from them. Never guess past a failed check.
- **Secrets.** Connector URLs contain keys and work like passwords. Show each one only to the person who needs it, never commit it to a repo, never put it in a file you share. If the person pastes a webhook key into the chat, use it once and remind them it is now in this chat's history.
- **Ask, don't assume,** whenever an answer changes what you do: which agents, which accounts, which bots, which Supabase organization.
- Track progress with a checklist the person can see (your task list, or a short list in your replies).

## Step 0: Ask the setup questions

Ask these together, in one message (use a form or multiple-choice card if your interface has one):

1. **Which agents do you want to connect?** For example: Claude (claude.ai or desktop), Claude Code, GrokBot, Cursor, ChatGPT, Codex, other. At least two.
2. **For each, how many accounts?** (Two Claude accounts means two separate connections.)
3. **GrokBot only: which one Bot should take tasks from the other agents?** Usually your main Bot. It gets the skill and, if wanted, the wake-up routine. Tell the person plainly: the connector is account-wide, so every Bot, including ones created earlier, can use codelegate. Every Bot also understands "log it", "catch up" and "check codelegate tasks" (one shared fact, Step 5). Only Bots with the skill save findings and decisions without being asked.
4. **How eagerly should tasks wake an agent?** Explain the trade-off in one line each and ask per wakeable account: `never` (tasks wait until the person next talks to that agent; zero background runs), `urgent` (default: only tasks marked urgent wake the owning bot), `always` (every task wakes the owning bot; one run per task).
5. **How can I reach Supabase?** a) I have a Supabase connector/MCP tool, b) I can run commands in a terminal, c) neither (the person will click through the dashboard with your guidance).
6. **Do you already have a free Supabase project for this, or should we make one?** Recommend a new free project used only for codelegate, so agent data never sits next to app data.

Write their answers down as your plan and show it back in two or three lines.

## Step 1: Supabase project

- Free plan limits: two active free projects per person (across all organizations where they are Owner or Admin). A project inside a paid organization is billed. If they need a free project and their only organization is paid, they create a new organization on the Free plan first.
- Have them create the project (or create it yourself if you have a Supabase tool and they confirm the organization). Region: the one nearest to them.
- **Check:** the project shows as healthy (status `ACTIVE_HEALTHY` in a tool, or the dashboard's home page without a "setting up" banner).

## Step 2: Database

Apply the three files in [`supabase/migrations/`](supabase/migrations/), in order: `…000000_codelegate.sql` (the schema), `…010000_wake_mode.sql`, `…020000_auto_summary.sql`. The server needs all three.

- (a) Supabase tool: apply each as a migration, named `codelegate`, `wake_mode`, `auto_summary`.
- (b) Terminal: `supabase login`, `supabase link --project-ref <ref>`, `supabase db push` (applies all three).
- (c) Dashboard: SQL Editor → New query → paste one whole file → Run; repeat for the next file.

**Check:** `select count(*), min(wake_mode) from codelegate.participants;` returns `0` and an empty value without an error (an error about `wake_mode` means the second file is missing), and Storage shows a private bucket `codelegate-files`.

## Step 3: Server

Deploy the edge function from [`supabase/functions/codelegate/`](supabase/functions/codelegate/) (six files: `index.ts`, `tools.ts`, `skills.ts`, `db.ts`, `storage.ts`, `deno.json`) with **JWT verification off** (the function checks its own keys).

- (a) Supabase tool: deploy function `codelegate` with all six files, entrypoint `index.ts`, import map `deno.json`, verify_jwt false.
- (b) Terminal: `supabase functions deploy codelegate --no-verify-jwt` from the repo root.
- (c) Dashboard: Edge Functions → Deploy a new function → Via editor → name `codelegate` → add the six files with the same names and contents → turn off "Verify JWT" → Deploy.

**Check:** `https://<ref>.supabase.co/functions/v1/codelegate` answers HTTP `401` with `Missing or invalid codelegate key`. A 404 means the function name or deploy is wrong; a 401 *without* that message means JWT verification is still on.

## Step 4: Keys for each agent account

Create one account per agent account from Step 0, plus one admin key for maintenance. Run in SQL (tool, terminal `psql`, or the SQL Editor):

```sql
select codelegate.add_agent('setup', 'admin', 'setup and maintenance', true);   -- admin key
select codelegate.add_agent('claude-main', 'claude', 'personal claude.ai');     -- one per agent account
select codelegate.add_agent('grok-main', 'grok', 'personal GrokBot');
```

Naming: account names are lowercase letters, digits, `-` or `_`. The second value is the agent type (`claude`, `grok`, `cursor`, `codex`, `chatgpt`...); handoffs are addressed to an agent type.

Each call returns a key `cd_…`. The connector URL for that account is:

```
https://<ref>.supabase.co/functions/v1/codelegate/<key>
```

Give each URL only to the person, for its own agent. The admin URL is for maintenance from an assistant they trust (it can add agents, rotate keys and set wake-ups); it does not need to stay connected.

**Check (if you can run Node and reach the internet):** `CODELEGATE_URL=https://<ref>.supabase.co/functions/v1/codelegate ADMIN_KEY=<admin key> node scripts/smoke-test.mjs` prints `ALL PASSED`. It creates two throwaway accounts, exercises every tool and removes what it made.

## Step 5: Connect each agent

Do these one agent at a time, with the person. After each, run its check.

Every agent needs two things, or it will only use codelegate when the person types "codelegate":
1. **The connector** (the URL from Step 4).
2. **A standing trigger in a place the app applies to every chat**: a skill, custom instructions, rules or a shared profile fact. A connector's own instructions are not enough: apps read them only after they have decided to use the connector, and "log it" or "catch up" alone does not make them decide that.

| Agent | Connector | Standing trigger |
|---|---|---|
| Claude | Custom connector | The codelegate skill |
| GrokBot | Custom MCP server (account-wide) | Skill on the main Bot, plus a shared profile fact for every other Bot |
| ChatGPT | Custom MCP server | A short paragraph in custom instructions |
| Cursor, Codex, others | MCP server settings | Rules file or `AGENTS.md` |

The trigger check is the same everywhere: in a **new** chat, without naming codelegate, say "catch up". The agent should call codelegate and report what other agents did. If it answers from its own memory, the standing trigger is missing.

### Claude (claude.ai, desktop, mobile)
1. Customize → Connectors → **+** → Add custom connector. Name `codelegate`, URL = its connector URL, OAuth fields empty → Add. (Availability of custom connectors depends on the Claude plan; on Team/Enterprise an owner may need to allow them.)
2. Skill: add [`skills/claude/SKILL.md`](skills/claude/SKILL.md) under Customize → Skills, or ask Claude in a chat to "save this as a skill" and paste the file.
3. **Check:** in a new chat, "Call codelegate status." It answers "You are claude-main (claude)". Then the trigger check: in another new chat, "catch up".

### Claude Code
1. `claude mcp add --transport http codelegate <connector URL>` (add `--scope user` to use it in every project).
2. Skill: copy `skills/claude/SKILL.md` to `~/.claude/skills/codelegate/SKILL.md`.
3. **Check:** `/mcp` lists codelegate as connected; ask "call codelegate status". Then the trigger check in a new session: "catch up".

### GrokBot
1. Connector: send any Bot "Add a custom MCP server (a custom server, not a catalog connector) named codelegate with this URL, no authentication: <connector URL>", or use Connect apps in the sidebar. Connectors are account-wide: every Bot on the account can then use it, including Bots created later. Nothing to repeat per Bot.
2. Skill, on the one Bot chosen in Step 0 only: send it "Save this as a skill named codelegate and follow it in every chat:" followed by [`skills/grok-bot/SKILL.md`](skills/grok-bot/SKILL.md). That Bot then saves findings, decisions and artifacts on its own.
   Optional, to skip approval prompts: in GrokBot settings → Permissions → App permissions → Open apps → codelegate, let its tools run without asking (they only read and write the person's own codelegate records). Permission rules decide whether an action needs approval; they don't make a Bot do anything, so they can't replace the skill.
   Other Bots need no setup to *use* codelegate, but they save only when asked: a Bot loads a connector's tools only when it decides to use that connector, and GrokBot has no setting that applies rules to every Bot. (Tested 2 Dec 2026: a fact in the person's shared profile memory reached every Bot, yet Bots without the skill still didn't save on their own.) Give the person the three short commands in every Bot, including ones created earlier, by sending the main Bot this once:
   ```text
   Remember this as a fact about me, shared with all my Bots: I use the codelegate connector as shared memory with my other AI agents. When I say "log it", save what we just found or decided to codelegate (not only your own memory). When I say "catch up" or "catch up on <topic>", check codelegate and tell me what my other agents did and what needs my answer. When I say "check codelegate tasks", pick up tasks waiting for this Bot there.
   ```
   ("Save" alone is ambiguous: a Bot with its own memory saves there.) To make another Bot save on its own too, send it the skill message above: one message, only for Bots that matter.
3. Urgent wake-ups (optional): on that same Bot, send "Create this routine, exactly as written:" followed by [`skills/grok-bot/ROUTINE.md`](skills/grok-bot/ROUTINE.md), and "Show me the routine's webhook URL; do not print its key."
4. Register each routine. The person copies the routine's **key** from the Bot's routine panel (the Bot cannot read it), then either runs in SQL:
   ```sql
   select codelegate.set_wake('grok-main', '<Bot name>', '<webhook URL>', '<webhook key>', true);  -- true = default Bot for this account
   ```
   or gives it to an assistant connected with the admin URL (`admin` tool, action `set_wake`). Use the Bot's real name: handoffs whose `owner` matches it wake that Bot.
5. Wake mode: if the person chose something other than `urgent` in Step 0, set it: `update codelegate.participants set wake_mode = '<never|always>' where name = 'grok-main';` (or `admin` → `set_mode`).
6. **Check:** the Bot's `status` call answers "You are grok-main (grok)", and its account line lists the Bots and when they are woken. Then the trigger check in the main Bot and in one other Bot: "catch up".

### Cursor
1. Settings → MCP → Add new MCP server, type HTTP/Streamable HTTP, URL = its connector URL (or add `{"mcpServers":{"codelegate":{"url":"<connector URL>"}}}` to `.cursor/mcp.json`).
2. Standing trigger: save the part of [`skills/any-agent/INSTRUCTIONS.md`](skills/any-agent/INSTRUCTIONS.md) below its `---` line as `.cursor/rules/codelegate.mdc`, starting the file with front matter `---` / `alwaysApply: true` / `---` so the rule applies to every chat. Replace `<me>` with "Cursor".
3. **Check:** the MCP settings show codelegate green with 7 tools; ask the agent to call `status`. Then the trigger check in a new chat.

### ChatGPT
Needs a paid plan, set up on chatgpt.com (the mobile app has no settings for it). Menu names change often; look for where ChatGPT adds apps, plugins or connectors.
1. Connector: Settings → **Plugins** (called Apps or Connectors on some accounts) → add a custom MCP server. Name `codelegate`, URL = its connector URL, authentication **none** (the key is in the URL). If there is no option to add a custom server, turn on **Developer mode** under the same page's advanced settings first.
2. Standing trigger: Settings → Personalization → **Custom instructions**, paste:
   ```text
   I use the codelegate connector as shared memory with my other AI agents. When I say "log it", save what we just found or decided to codelegate (not only your own memory). When I say "catch up" or "catch up on <topic>", check codelegate and tell me what my other agents did and what needs my answer. When I say "check codelegate tasks", pick up tasks waiting for you there.
   ```
   Use custom instructions, not "remember this": with ChatGPT's memory turned off, a remembered rule lasts only for that chat (tested 4 Dec 2026). The full [`skills/any-agent/INSTRUCTIONS.md`](skills/any-agent/INSTRUCTIONS.md) is too long for this box; the connector's own instructions cover the rest once it is in use.
3. If ChatGPT shows codelegate as something to switch on per chat (for example **+** → Developer mode → codelegate), switch it on in chats that should use it. ChatGPT may ask to confirm actions that write; that is its own safeguard.
4. **Check:** "call codelegate status" answers "You are chatgpt-main (chatgpt)". Then the trigger check in a new chat: "catch up".

ChatGPT has no inbound webhook, so tasks for it wait until the person says "check codelegate tasks" there.

### Codex and other MCP clients
- Add the connector URL as a remote (HTTP) MCP server. A client that only supports local (stdio) servers can use the bridge `npx -y mcp-remote <connector URL>` as the server command.
- Standing trigger: the part of [`skills/any-agent/INSTRUCTIONS.md`](skills/any-agent/INSTRUCTIONS.md) below its `---` line, in the agent's standing instructions (Codex: `~/.codex/AGENTS.md` for every project). Where the box is small, use the ChatGPT paragraph above.
- **Check:** `status` answers with the right account; then the trigger check.

## Step 6: Round trip

1. In agent A: "Save a decision on codelegate workstream `setup-test`: we use codelegate for handoffs." **Check:** "Saved decision in setup-test."
2. In agent A: "Hand <agent B> a task on `setup-test`: reply with today's date and where you checked it." **Check:** a task id, "Queued".
3. In agent B: "Check codelegate tasks." It claims and completes the task. **Check:** the result names what it checked.
4. Back in agent A: any codelegate call shows "updates on 1 task(s) you sent"; "show the result" lists it with its outcome.
5. If a Bot has a wake-up routine: repeat step 2 with "urgent, owner <Bot name>". **Check:** the Bot posts "New task from …" within a minute.
6. Clean up: with the admin URL, `admin` action `delete_workstream`, workstream `setup-test`.

## Keeping skills current

The skill files in `skills/` are the source of truth. When they change, run `node scripts/sync-skills.mjs` and redeploy the function (Step 3); CI fails if you forget the sync. Then tell each agent that has the skill "update your codelegate skill": it fetches the latest text from the server (`status` with `skill`) and replaces its copy. Claude shows a card to accept; GrokBot replaces it directly. Cursor and Codex: "update your codelegate instructions" (they rewrite their rules file). The short paragraphs (GrokBot's shared fact, ChatGPT's custom instructions) only name the commands and rarely change.

## Step 7: Finish

Tell the person:
- which agents and Bots are connected, which Bots wake for urgent tasks;
- where their connector URLs are needed again (reconnecting an app) and that `admin` → `rotate_key` replaces a leaked one;
- free projects pause after a week without activity; any agent call counts as activity, and a paused project can be restored from the dashboard;
- the everyday phrases: "log it", "catch up" (or "catch up on <topic>"), "check codelegate tasks", "hand this to Grok" (add "urgent" to wake it now).

Report anything you could not finish, and why.
