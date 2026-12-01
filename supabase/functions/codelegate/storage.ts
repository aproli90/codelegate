import { createClient } from '@supabase/supabase-js'

export const BUCKET = 'codelegate-files'

// Newer projects expose SUPABASE_SECRET_KEYS ({"default":"sb_secret_..."});
// older ones SUPABASE_SERVICE_ROLE_KEY.
function serviceKey(): string {
  const legacy = Deno.env.get('SUPABASE_SERVICE_ROLE_KEY')
  if (legacy) return legacy
  const keys = Deno.env.get('SUPABASE_SECRET_KEYS')
  if (keys) {
    const parsed = JSON.parse(keys) as Record<string, string>
    const k = parsed.default ?? Object.values(parsed)[0]
    if (k) return k
  }
  throw new Error('No service key available to the function')
}

let client: ReturnType<typeof createClient> | null = null
export function bucket() {
  client ??= createClient(Deno.env.get('SUPABASE_URL')!, serviceKey(), {
    auth: { persistSession: false, autoRefreshToken: false },
  })
  return client.storage.from(BUCKET)
}

export function safeName(filename: string): string {
  const cleaned = filename.normalize('NFKD').replace(/[^\w.\-]+/g, '_').replace(/^_+|_+$/g, '')
  return (cleaned || 'file').slice(-120)
}
