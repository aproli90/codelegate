import postgres from 'postgres'

// One pool per isolate; prepare:false keeps it compatible with the pooler.
export const sql = postgres(Deno.env.get('SUPABASE_DB_URL')!, {
  prepare: false,
  max: 3,
  idle_timeout: 20,
  connect_timeout: 10,
})

export type Me = { id: string; name: string; agent: string; label: string | null; is_admin: boolean }

async function sha256Hex(text: string): Promise<string> {
  const buf = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(text))
  return [...new Uint8Array(buf)].map((b) => b.toString(16).padStart(2, '0')).join('')
}

export async function accountForKey(key: string): Promise<Me | null> {
  if (!/^cd_[0-9a-f]{48}$/.test(key)) return null
  const rows = await sql<Me[]>`
    update codelegate.participants set last_seen_at = now()
     where key_hash = ${await sha256Hex(key)} and active
    returning id, name, agent, label, is_admin`
  return rows[0] ?? null
}
