// End-to-end test of a deployed codelegate server. Needs only an admin key:
// it creates two throwaway agent accounts, runs every tool, then removes them.
//
//   CODELEGATE_URL=https://<ref>.supabase.co/functions/v1/codelegate \
//   ADMIN_KEY=cd_... node scripts/smoke-test.mjs
//
// Or against a server run locally (see CLAUDE.md), with SKIP_FILES=1.
//
// Uses the 2025-06-18 streamable-HTTP protocol, as most MCP clients do today.
const { CODELEGATE_URL: BASE, ADMIN_KEY } = process.env
if (!BASE || !ADMIN_KEY) {
  console.error('Set CODELEGATE_URL and ADMIN_KEY')
  process.exit(2)
}
const RUN = Date.now().toString(36)
const WS = `smoke-${RUN}`
let failures = 0
let id = 0

async function rpc(key, method, params = {}) {
  const res = await fetch(`${BASE}/${key}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', Accept: 'application/json, text/event-stream', 'MCP-Protocol-Version': '2025-06-18' },
    body: JSON.stringify({ jsonrpc: '2.0', id: ++id, method, params }),
  })
  const raw = await res.text()
  const body = raw.startsWith('{') ? raw : raw.split('\n').filter((l) => l.startsWith('data:')).map((l) => l.slice(5)).pop()
  return { status: res.status, json: body ? JSON.parse(body) : null }
}
async function call(key, name, args = {}) {
  const r = await rpc(key, 'tools/call', { name, arguments: args })
  const res = r.json?.result
  return { ok: r.status === 200 && !!res && !res.isError, text: res?.content?.map((c) => c.text).join('\n') ?? JSON.stringify(r.json) }
}
function check(label, cond, detail = '') {
  console.log(`${cond ? 'PASS' : 'FAIL'}  ${label}${!cond && detail ? `\n      ${detail.slice(0, 500)}` : ''}`)
  if (!cond) failures++
}
const uuidIn = (t) => t.match(/[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}/)?.[0]
const keyIn = (t) => t.match(/cd_[0-9a-f]{48}/)?.[0]
const CTX = 'Goal: list the plan names on the public pricing page. Done = every plan name, with a link to the page you read.'

// --- auth and setup --------------------------------------------------------
check('no key → 401', (await fetch(BASE, { method: 'POST' })).status === 401)
check('bad key → 401', (await rpc('cd_' + '0'.repeat(48), 'tools/list')).status === 401)
const adminTools = (await rpc(ADMIN_KEY, 'tools/list')).json?.result?.tools?.map((t) => t.name) ?? []
check('admin sees the admin tool', adminTools.includes('admin'), adminTools.join(','))

let r = await call(ADMIN_KEY, 'admin', { action: 'add_agent', account: `t-${RUN}-a`, agent: 'claude', label: 'smoke' })
const A = keyIn(r.text)
r = await call(ADMIN_KEY, 'admin', { action: 'add_agent', account: `t-${RUN}-b`, agent: `grok${RUN}`, label: 'smoke' })
const B = keyIn(r.text)
check('admin add_agent returns connector URLs', !!A && !!B, r.text)
const BAGENT = `grok${RUN}`

const init = await rpc(A, 'initialize', { protocolVersion: '2025-06-18', capabilities: {}, clientInfo: { name: 'smoke', version: '1' } })
check('initialize', init.json?.result?.serverInfo?.name === 'codelegate', JSON.stringify(init.json))
const tl = (await rpc(A, 'tools/list')).json?.result?.tools ?? []
const names = tl.map((t) => t.name)
const toolTokens = Math.round(JSON.stringify(tl).length / 4)
check(`agents see 7 tools, no admin (${names.join(', ')})`, names.length === 7 && !names.includes('admin'))
check(`tool definitions are small (~${toolTokens} tokens)`, toolTokens < 2500)

// wake-up targets: two bots on B; both URLs answer 401, which still proves routing
// Wake targets must be https; any https URL proves routing (the reply names the bot either way).
const hook = (n) => (BASE.startsWith('https:') ? `${BASE}/not-a-key-${n}` : `https://example.invalid/not-a-key-${n}`)
await call(ADMIN_KEY, 'admin', { action: 'set_wake', account: `t-${RUN}-b`, bot: 'Master', url: hook(1), key: 'k1', default: true })
r = await call(ADMIN_KEY, 'admin', { action: 'set_wake', account: `t-${RUN}-b`, bot: 'Project bot', url: hook(2), key: 'k2' })
check('admin set_wake', r.ok, r.text)

// --- context -----------------------------------------------------------------
r = await call(A, 'status')
check('status', r.ok && r.text.includes(`t-${RUN}-b`) && r.text.includes('Project bot'), r.text)
check('status reports server and database versions, no update notice', /codelegate server [\d.]+, database \d+/.test(r.text) && !r.text.includes('needs a database update'), r.text.slice(0, 200))
for (const skill of ['claude', 'grok', 'any']) {
  r = await call(A, 'status', { skill })
  check(`status serves the ${skill} skill`, r.ok && /\nBEGIN\n[\s\S]+codelegate[\s\S]+\nEND/.test(r.text), r.text.slice(0, 200))
}
r = await call(A, 'save', { workstream: WS, kind: 'decision', text: 'Use Postgres full text search for recall', title: 'Smoke', by: 'test chat' })
check('save creates workstream', r.ok, r.text)
r = await call(A, 'save', { workstream: WS, kind: 'summary', text: 'Testing codelegate end to end.' })
check('save summary', r.ok, r.text)
r = await call(B, 'brief', { workstream: WS })
check('brief shows summary, entry and author label', r.ok && r.text.includes('Testing codelegate') && r.text.includes('/ test chat'), r.text)
r = await call(B, 'search', { query: 'postgres search' })
check('search', r.ok && r.text.includes('Postgres'), r.text)
const longText = 'Long entry for the full-text read test. ' + 'x'.repeat(500) + ' END-OF-LONG-ENTRY'
await call(A, 'save', { workstream: WS, kind: 'fact', text: longText })
r = await call(B, 'brief', { workstream: WS })
const fullId = (r.text.match(/brief entry=(\d+)/) || [])[1]
check('brief marks a shortened entry with how to read it', !!fullId && !r.text.includes('END-OF-LONG-ENTRY'), r.text)
r = await call(B, 'brief', { workstream: WS, entry: Number(fullId) })
check('brief entry=<id> returns the full text', r.ok && r.text.includes('END-OF-LONG-ENTRY'), r.text)

// --- handoffs ------------------------------------------------------------------
r = await call(A, 'handoff', { workstream: WS, to_agent: BAGENT, task: 'Check pricing', context: 'thin' })
check('thin context refused', !r.ok, r.text)
r = await call(A, 'handoff', { workstream: WS, to_agent: BAGENT, task: 'Check pricing', context: CTX })
const h1 = uuidIn(r.text)
check('non-urgent handoff queues without waking', r.ok && r.text.includes('Queued'), r.text)
r = await call(A, 'handoff', { workstream: WS, to_agent: BAGENT, task: 'Urgent check', context: CTX, owner: 'Project bot', urgent: true })
check('urgent handoff wakes only the owner bot', r.text.includes('Project bot') && !r.text.includes('Master'), r.text)
r = await call(A, 'handoff', { workstream: WS, to_agent: BAGENT, task: 'Urgent, owner without a wake-up', context: CTX, owner: 'Nobody', urgent: true })
check('urgent handoff for an owner without a wake-up wakes the default bot to hand it over', r.ok && r.text.includes('Master') && r.text.includes('hand it to Nobody'), r.text)
r = await call(A, 'handoff', { workstream: WS, to_agent: BAGENT, task: 'Urgent, no owner', context: CTX, urgent: true })
check('urgent handoff without an owner wakes the default bot', r.text.includes('Master'), r.text)
await call(ADMIN_KEY, 'admin', { action: 'set_mode', account: `t-${RUN}-b`, mode: 'never' })
r = await call(A, 'handoff', { workstream: WS, to_agent: BAGENT, task: 'Urgent but wake-ups off', context: CTX, urgent: true })
check('wake mode "never": urgent task is not woken', r.ok && r.text.includes('not woken') && !r.text.includes('Woken now'), r.text)
await call(ADMIN_KEY, 'admin', { action: 'set_mode', account: `t-${RUN}-b`, mode: 'always' })
r = await call(A, 'handoff', { workstream: WS, to_agent: BAGENT, task: 'Not urgent, always mode', context: CTX, owner: 'Project bot' })
check('wake mode "always": a normal task tries the owner bot', r.text.includes('Project bot'), r.text)
r = await call(ADMIN_KEY, 'admin', { action: 'set_mode', account: `t-${RUN}-b`, mode: 'urgent' })
check('admin set_mode', r.ok, r.text)
r = await call(B, 'save', { workstream: WS, kind: 'fact', text: 'ping' })
check('notice line tells B about waiting tasks', r.text.includes('task(s) waiting for you'), r.text)
r = await call(A, 'task', { action: 'claim', id: h1 })
check('wrong agent cannot claim', !r.ok, r.text)
r = await call(B, 'task', { action: 'claim', id: h1 })
check('claim returns context', r.ok && r.text.includes('pricing page'), r.text)
r = await call(B, 'task', { action: 'complete', id: h1, outcome: 'done', result: 'Free, Pro', checked: 'pricing page', not_checked: 'enterprise page' })
check('"done" with unchecked sources refused', !r.ok && r.text.includes('partial'), r.text)
r = await call(B, 'task', { action: 'complete', id: h1, outcome: 'partial', result: 'Free, Pro', checked: 'pricing page', not_checked: 'enterprise page', by: 'Project bot' })
check('complete as partial', r.ok && r.text.includes('PARTIAL'), r.text)
r = await call(A, 'save', { workstream: WS, kind: 'fact', text: 'ping' })
check('sender is told a result arrived', r.text.includes('updates on 1 task'), r.text)
r = await call(A, 'task', { action: 'list', scope: 'sent' })
check('sent list shows unverified result with checked / not checked', r.ok && r.text.includes('PARTIAL') && r.text.includes('NOT checked: enterprise'), r.text)
r = await call(A, 'save', { workstream: WS, kind: 'fact', text: 'ping' })
check('result notice clears once read', !r.text.includes('updates on'), r.text)
r = await call(B, 'task', { action: 'correct', id: h1, correction: 'There is also a Team plan on the enterprise page.', checked: 'enterprise page', outcome: 'done', by: 'Project bot' })
check('correct', r.ok, r.text)
r = await call(A, 'status')
check('sender sees CORRECTED in status', r.text.includes('CORRECTED'), r.text)
r = await call(A, 'brief', { workstream: WS })
check('brief shows the correction', r.text.includes('CORRECTION'), r.text)
r = await call(A, 'handoff', { workstream: WS, to_agent: BAGENT, task: 'Answer from the other bot', context: CTX })
const hf = uuidIn(r.text)
await call(B, 'task', { action: 'claim', id: hf })
r = await call(B, 'task', { action: 'forward', id: hf, owner: 'Project bot', result: 'this lives in the Project bot chat' })
check('forward puts the task back in the queue for its owner', r.ok && r.text.includes('back in the queue for Project bot'), r.text)
r = await call(B, 'task', { action: 'claim', id: hf })
check('a forwarded task can be claimed again, with the note in its context', r.ok && r.text.includes('Forwarded by') && r.text.includes('Owner: Project bot'), r.text)
await call(B, 'task', { action: 'complete', id: hf, outcome: 'failed', result: 'test', checked: 'test', not_checked: 'nothing' })

// --- files (skipped with SKIP_FILES=1: a server run locally has no Supabase Storage) ------
if (!process.env.SKIP_FILES) {
const png = 'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=='
r = await call(A, 'files', { action: 'upload', workstream: WS, filename: 'pixel.png', content_type: 'image/png', base64: png })
const f1 = uuidIn(r.text)
check('files upload', r.ok && !!f1, r.text)
r = await call(B, 'files', { action: 'link', id: f1, minutes: 5 })
const dl = r.text.split('\n').find((l) => l.startsWith('https://'))
check('files link', r.ok && !!dl, r.text)
if (dl) check('download matches upload', Buffer.from(await (await fetch(dl)).arrayBuffer()).toString('base64') === png)
// ChatGPT's way: it passes a file object with a download link (declared through openai/fileParams).
const filesTool = tl.find((t) => t.name === 'files')
check('files declares file for ChatGPT (openai/fileParams)', JSON.stringify(filesTool?._meta ?? {}).includes('"openai/fileParams":["file"]'), JSON.stringify(filesTool?._meta))
if (dl) {
  r = await call(A, 'files', { action: 'upload', workstream: WS, file: { download_url: dl, file_id: 'file_smoke', mime_type: 'image/png', file_name: 'from-chatgpt.png' } })
  check('files upload with a file object fetches it', r.ok && r.text.includes('from-chatgpt.png') && r.text.includes('(70 bytes)'), r.text)
}
r = await call(B, 'files', { action: 'upload_url', workstream: WS, filename: 'notes.txt', content_type: 'text/plain' })
const up = r.text.match(/"(https:[^"]+)"$/m)?.[1]
check('files upload_url', r.ok && !!up, r.text)
if (up) check('PUT to upload link', (await fetch(up, { method: 'PUT', headers: { 'Content-Type': 'text/plain' }, body: 'hello' })).ok)
r = await call(A, 'files', { action: 'list', workstream: WS })
check('files list', r.ok && r.text.includes('pixel.png') && r.text.includes('notes.txt') && r.text.includes('from-chatgpt.png') && !r.text.includes('not received'), r.text)
}

// --- cleanup -------------------------------------------------------------------
r = await call(ADMIN_KEY, 'admin', { action: 'delete_workstream', workstream: WS })
check('admin delete_workstream removes the workstream and its files', r.ok && r.text.includes(process.env.SKIP_FILES ? 'Deleted' : '3 file'), r.text)
await call(ADMIN_KEY, 'admin', { action: 'deactivate', account: `t-${RUN}-a` })
await call(ADMIN_KEY, 'admin', { action: 'deactivate', account: `t-${RUN}-b` })

console.log(`\nTool definitions for an agent: ~${toolTokens} tokens`)
console.log(failures ? `${failures} FAILED` : 'ALL PASSED')
process.exit(failures ? 1 : 0)
