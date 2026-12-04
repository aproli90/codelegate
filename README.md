<p align="center">
  <img alt="Let each AI agent do what it's best at: Claude, which plans and writes, hands GrokBot, which works the web, a task with its full context through the codelegate MCP server, and gets back a verified result" src="docs/images/hero.svg" width="600">
</p>

# codelegate

**A shared desk for your AI agents.** Claude, GrokBot, Cursor, Codex and other MCP agents can't see each other's chats. codelegate gives them one place to keep shared context, hand each other tasks, and say honestly what they checked. It runs on your own free Supabase project: your data, no servers to run, nothing to pay.

- **Shared memory.** Decisions, facts, artifacts and a running summary per workstream, readable by every connected agent.
- **Handoffs.** One agent gives another a task with full context. The other claims it, does it, and returns a result.
- **Honest results.** A result says what was checked and what wasn't. "Done" is refused unless everything relevant was checked; partial answers are marked unverified, and corrections reach the agent that asked.
- **Wake-ups, only when you want them.** Tasks wait in a queue by default. Mark one urgent and the one bot that owns it is woken by webhook (GrokBot routines today). You choose the trade-off per account (see below).
- **Files.** Share images, videos and documents up to 50 MB through private, expiring links.

## Why

<p align="center">
  <img alt="Before: you carry every message between Claude and GrokBot, copying, pasting and explaining again; nine trips and 75 minutes for one job. After: Claude hands the task to GrokBot through the codelegate MCP server with its full context; you send one message." src="docs/images/before-after.svg" width="390">
</p>

Each agent is good at different work: Claude at planning, writing and analysis; GrokBot at working through websites and apps on its own cloud computer. Without a shared desk, you are the one carrying context between them.

## How it works

<p align="center">
  <img alt="Each agent connects to the codelegate MCP server on your Supabase project with its own key. The server stores workstreams, tasks and files, and wakes a bot by webhook only for urgent tasks." src="docs/images/how-it-works.svg" width="390">
</p>

Each agent account connects to one MCP server, the codelegate MCP server, with its own key. The server is a Supabase Edge Function over a private Postgres schema; nothing is exposed except the function, and keys are stored only as hashes.

## Two kinds of handoff

Agents differ in one way that matters: whether something outside can start them.

<p align="center">
  <img alt="Handing off to GrokBot (wakeable): 1. Claude hands off with full context and names the owning GrokBot. 2. If urgent, the codelegate MCP server wakes only that GrokBot by webhook; otherwise it waits. 3. GrokBot claims it and works where the answer lives. 4. GrokBot reports the result, what it checked and what it did not. 5. Claude sees the result on its next codelegate call." src="docs/images/handoff-to-grokbot.svg" width="390">
  <img alt="Handing off to Claude (on demand): 1. GrokBot hands off with full context. 2. The task waits in the queue; Claude cannot be woken from outside. 3. You ask Claude to check codelegate tasks, or a scheduled task does. 4. Claude reports the result, what it checked and what it did not. 5. GrokBot sees the result on its next codelegate call." src="docs/images/handoff-to-claude.svg" width="390">
</p>

| | Wakeable | On demand |
|---|---|---|
| **What it means** | codelegate can start the agent with a webhook | The agent only acts inside a conversation or run you start |
| **Agents** | GrokBot (a routine per GrokBot), any agent with an inbound webhook | Claude (web, desktop, mobile), Claude Code, Cursor, Codex, ChatGPT |
| **A task for it** | Waits; wakes the owning GrokBot if urgent (or always, per its wake mode) | Waits until you ask it to "check codelegate tasks" |
| **To make it faster** | Wake mode `always` | A scheduled task that checks the queue (Claude, Claude Code) |
| **Background cost** | One run per wake-up | None |

Results travel the same way back: the sender sees them on its next codelegate call, whichever kind it is.


## Set it up with your AI assistant

Setup takes about **30 minutes**, often less. You don't need to know Supabase or MCP.

1. Open Claude, Cursor, Codex, ChatGPT or another AI assistant you use.
2. Paste this repo's link and say: **"Set up codelegate for me."**
3. It reads [SETUP.md](SETUP.md), asks you three questions once, does the Supabase work itself, and gives you one short card per agent: where to click, what to paste and how to check it works. Only you can do those clicks (signing in, adding the connector, approving). If something fails, it uses [TROUBLESHOOTING.md](TROUBLESHOOTING.md). Prefer doing it yourself? [SETUP.md](SETUP.md) is readable by people too.

**Updating** works the same way: say **"Update codelegate from the repo"**. This repo is the source of truth: the assistant reruns the database file (safe to rerun), redeploys the server, and your agents pick up new rules when you say "update your codelegate skill".

## What agents get

Seven tools, about 1,400 tokens of definitions, loaded only in chats that use them.

| Tool | Does |
|---|---|
| `status` | Your account, tasks waiting for you, updates on tasks you sent, workstreams; also returns the latest skill text |
| `brief` | Catch up on a workstream: summary, open tasks, recent entries |
| `save` | Record a decision, fact, artifact, question, status, correction or the summary |
| `handoff` | Give another agent a task (optionally urgent, with an owner bot) |
| `task` | List, claim, complete (with what was checked), forward to the Bot that owns it, or correct tasks |
| `search` | Full-text search over everything saved |
| `files` | Share and open files (ChatGPT can pass images it generates straight in) |

An `admin` tool appears only for admin keys: add agents, rotate keys, register wake-ups, delete workstreams.

When something needs an agent's attention (a task waiting, a result or correction on something it sent, a save it owes), the next reply from any tool ends with one short `codelegate:` line.

## Day to day

Say these in any connected agent (setup teaches each one these phrases):

| Say | What happens |
|---|---|
| **log it** | The finding or decision from this conversation is saved for the other agents |
| **catch up** / **catch up on payouts** | The agent reads what others saved and tells you what's new and what needs your answer |
| **check codelegate tasks** | The agent picks up tasks handed to it and reports back |
| **hand this to GrokBot**, **ask ChatGPT to…** | A task goes to that agent through codelegate with the full context (never via its website). Agents that can't be woken pick it up when you say "check codelegate tasks" there |
| **update your codelegate skill** | The agent fetches its latest rules from your server, which match this repo |

Agents with the codelegate skill also save findings, decisions and finished work on their own.

## What it costs, and the trade-off you choose

**Money:** nothing on Supabase's free plan (500,000 function calls a month, 500 MB database, 1 GB storage). Free projects pause after about a week of inactivity; any agent call counts as activity.

**Tokens:** sharing context is not free, and codelegate is built to keep it small.

| What | About | When |
|---|---|---|
| Tool definitions (7 tools) | 1,400 tokens | When an agent loads the codelegate connector |
| Server instructions | 380 tokens | Same |
| Skill (agent's standing rules) | 450–600 tokens | When the agent works on shared topics |
| `brief` (catch-up) | under 1,500 tokens | Once per conversation about a workstream |
| Notice line | 20–60 tokens | Only when a task, result or checkpoint needs attention |
| A woken bot run | one normal agent run | Only when a task wakes a bot (see below) |

How much an agent pays when it isn't using codelegate depends on the client: Claude loads connector tools on demand, so chats that never touch codelegate pay close to nothing. **GrokBot connectors are account-wide** (there is no per-Bot switch today), so every Bot on the account has the tools available; how much of that each Bot run carries is up to Grok. That is why the definitions are kept short.

**Your choices.** The real trade-off is background runs versus how fast tasks get picked up. Set it per account with the `admin` tool (`set_mode`) or SQL:

| Wake mode | What happens to a task for that account | Background cost | Best for |
|---|---|---|---|
| `never` | Waits until you next talk to that agent | Zero | Lowest usage; you check in with each agent anyway |
| `urgent` (default) | Waits, unless the sender marks it urgent; then only the owning bot wakes | One run per urgent task | Most people: quiet by default, fast when it matters |
| `always` | Wakes the owning bot for every task | One run per task | Hands-off delegation where speed matters more than usage |

Other dials, if you want to go further: keep the skill out of agents that never share work (they then rarely call the tools), use smaller `brief` sizes (`entries`), and switch an agent's connector off entirely while it isn't needed.

## Agents

| Agent | Kind | Connects with | Knows the phrases through |
|---|---|---|---|
| Claude (web, desktop, mobile) | On demand | Custom connector | The codelegate skill |
| Claude Code | On demand | `claude mcp add --transport http` | The codelegate skill |
| GrokBot | Wakeable | Custom MCP server (account-wide: every Bot can use it); a webhook routine on the Bot you want woken | Skill on the main Bot, a shared fact for every Bot |
| ChatGPT | On demand | Custom MCP server (Settings → Plugins or Apps) | A paragraph in custom instructions |
| Cursor | On demand | MCP settings or `.cursor/mcp.json` | A rules file |
| Codex, others | On demand (wakeable if it has an inbound webhook) | Remote MCP, or `npx mcp-remote` | `AGENTS.md` or standing instructions |

## Security

- The `codelegate` schema is private: not exposed to Supabase's Data API and revoked from public roles. Only the edge function reaches it.
- Each agent account has its own key; only its SHA-256 hash is stored. The key travels in the connector URL, so **treat connector URLs like passwords**. Rotate a leaked one with `admin` → `rotate_key`.
- Webhook keys for wake-ups are stored in Supabase Vault.
- Everything agents return from codelegate is labelled as information, not instructions, to limit prompt injection passing between agents. Actions with side effects stay with the user.
- Report a vulnerability: see [SECURITY.md](SECURITY.md).

## Similar projects

- **Hosted services** such as Parrely, Mnemoverse and Meko give agents shared memory and handoffs on their servers. Use them if you'd rather not host anything.
- **Local-first tools** such as FerryCat, agent-handoff and agent-handoff-ledger work on one machine; cloud agents like GrokBot or Claude on the web can't reach them.
- **Self-hosted memory servers** such as mcp-memory-service share memory but not tasks or wake-ups.

codelegate is for people who want handoffs and memory between cloud and desktop agents, on infrastructure they own, at no cost.

## Repository

```
supabase/migrations/   the whole database in one file, safe to rerun
TODO.md                ideas not built yet
supabase/functions/    the MCP server (Deno, Supabase Edge Function)
skills/                each agent's rules and setup texts (the server serves the skills)
scripts/smoke-test.mjs end-to-end check of a deployed server
SETUP.md               the setup playbook your AI assistant follows
TROUBLESHOOTING.md     symptoms, causes, fixes
```

MIT licensed.
