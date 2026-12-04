-- codelegate: shared memory and task handoffs between AI agents.
--
-- This one file is the whole database. It is safe to run again: on a fresh
-- project it creates everything, on an existing one it adds what is missing
-- and refreshes the functions. To update an install, run the latest version
-- of this file again. Contributors: keep every statement re-runnable
-- (if not exists, or replace, add column if not exists).
--
-- Everything lives in the private `codelegate` schema. It is not exposed to the
-- Data API and is revoked from anon/authenticated: the only way in is the
-- `codelegate` edge function, which connects over SUPABASE_DB_URL and
-- authenticates each caller by a per-account key (stored only as a hash).

create extension if not exists pgcrypto with schema extensions;

create schema if not exists codelegate;
revoke all on schema codelegate from public, anon, authenticated;

-- One row per agent account (a Claude account, a GrokBot account, a Cursor
-- install...). `agent` is free text: claude, grok, cursor, codex, chatgpt...
create table if not exists codelegate.participants (
  id            uuid primary key default gen_random_uuid(),
  name          text not null unique check (name ~ '^[a-z0-9][a-z0-9_-]{1,40}$'),
  agent         text not null check (agent ~ '^[a-z0-9][a-z0-9_-]{1,30}$'),
  label         text,
  key_hash      text not null unique,
  is_admin      boolean not null default false,
  active        boolean not null default true,
  created_at    timestamptz not null default now(),
  last_seen_at  timestamptz,
  -- When this account's bots are woken: never | urgent (default) | always.
  wake_mode     text not null default 'urgent' check (wake_mode in ('never', 'urgent', 'always'))
);
alter table codelegate.participants
  add column if not exists wake_mode text not null default 'urgent' check (wake_mode in ('never', 'urgent', 'always'));

-- Bots inside an account that can be woken by webhook (for example several
-- GrokBot Bots on one account). A handoff marked urgent wakes the bot named
-- as its owner, else the account's default bot. Nothing is woken otherwise.
create table if not exists codelegate.bots (
  id                 uuid primary key default gen_random_uuid(),
  participant_id     uuid not null references codelegate.participants(id) on delete cascade,
  name               text not null check (length(name) between 1 and 80),
  webhook_url        text not null check (webhook_url ~ '^https://'),
  webhook_secret_id  uuid not null,           -- vault.secrets id of the bearer key
  is_default         boolean not null default false,
  created_at         timestamptz not null default now()
);
create unique index if not exists bots_name_idx on codelegate.bots (participant_id, lower(name));

create table if not exists codelegate.workstreams (
  id                  uuid primary key default gen_random_uuid(),
  slug                text not null unique check (slug ~ '^[a-z0-9][a-z0-9-]{1,60}$'),
  title               text not null,
  summary             text not null default '',
  summary_updated_by  uuid references codelegate.participants(id) on delete set null,
  summary_updated_at  timestamptz,
  status              text not null default 'active' check (status in ('active', 'archived')),
  created_by          uuid references codelegate.participants(id) on delete set null,
  created_at          timestamptz not null default now(),
  updated_at          timestamptz not null default now()
);

create table if not exists codelegate.handoffs (
  id                  uuid primary key default gen_random_uuid(),
  workstream_id       uuid not null references codelegate.workstreams(id) on delete cascade,
  from_participant    uuid not null references codelegate.participants(id) on delete cascade,
  from_label          text,
  to_agent            text not null,
  to_participant      uuid references codelegate.participants(id) on delete cascade,
  owner               text,                -- bot, chat or project that holds the answer
  urgent              boolean not null default false,
  task                text not null check (length(task) between 1 and 4000),
  context             text not null check (length(context) between 80 and 20000),
  status              text not null default 'pending'
                      check (status in ('pending', 'claimed', 'done', 'partial', 'needs_input', 'failed', 'cancelled')),
  claimed_by          uuid references codelegate.participants(id) on delete set null,
  claimed_at          timestamptz,
  result              text,
  checked             text,
  not_checked         text,
  completed_by_label  text,
  completed_at        timestamptz,
  correction          text,
  corrected_at        timestamptz,
  sender_seen_at      timestamptz,
  wake_status         text,
  created_at          timestamptz not null default now()
);
create index if not exists handoffs_inbox_idx on codelegate.handoffs (to_agent, status, created_at);
create index if not exists handoffs_sender_idx on codelegate.handoffs (from_participant, status);

create table if not exists codelegate.entries (
  id                bigint generated always as identity primary key,
  workstream_id     uuid not null references codelegate.workstreams(id) on delete cascade,
  participant_id    uuid not null references codelegate.participants(id) on delete cascade,
  kind              text not null check (kind in ('decision', 'fact', 'artifact', 'question', 'status', 'correction')),
  body              text not null check (length(body) between 1 and 20000),
  author_label      text,
  corrects_handoff  uuid references codelegate.handoffs(id) on delete set null,
  created_at        timestamptz not null default now(),
  search            tsvector generated always as (to_tsvector('english', body)) stored
);
create index if not exists entries_ws_idx on codelegate.entries (workstream_id, created_at desc);
create index if not exists entries_search_idx on codelegate.entries using gin (search);

-- Per account and workstream: last read/write, for the "checkpoint due" and
-- "new entries" notices.
create table if not exists codelegate.activity (
  participant_id      uuid not null references codelegate.participants(id) on delete cascade,
  workstream_id       uuid not null references codelegate.workstreams(id) on delete cascade,
  last_read_at        timestamptz,
  last_write_at       timestamptz,
  unsaved_since       timestamptz,
  last_seen_entry_id  bigint,
  primary key (participant_id, workstream_id)
);

create table if not exists codelegate.files (
  id              uuid primary key default gen_random_uuid(),
  workstream_id   uuid not null references codelegate.workstreams(id) on delete cascade,
  participant_id  uuid not null references codelegate.participants(id) on delete cascade,
  path            text not null unique,
  filename        text not null,
  content_type    text,
  note            text,
  created_at      timestamptz not null default now()
);

insert into storage.buckets (id, name, public, file_size_limit)
values ('codelegate-files', 'codelegate-files', false, 52428800)
on conflict (id) do nothing;

do $$
declare t text;
begin
  foreach t in array array['participants','bots','workstreams','handoffs','entries','activity','files'] loop
    execute format('alter table codelegate.%I enable row level security', t);
  end loop;
end $$;
revoke all on all tables in schema codelegate from public, anon, authenticated;

-- ---------------------------------------------------------------------------
-- Admin helpers. Also reachable through the `admin` tool with an admin key.
-- ---------------------------------------------------------------------------
create or replace function codelegate.add_agent(
  p_name text, p_agent text, p_label text default null, p_is_admin boolean default false
) returns text
language plpgsql security definer set search_path = '' as $$
declare v_key text := 'cd_' || encode(extensions.gen_random_bytes(24), 'hex');
begin
  insert into codelegate.participants (name, agent, label, is_admin, key_hash)
  values (p_name, p_agent, p_label, p_is_admin, encode(extensions.digest(v_key, 'sha256'), 'hex'));
  return v_key;
end $$;

create or replace function codelegate.rotate_key(p_name text) returns text
language plpgsql security definer set search_path = '' as $$
declare v_key text := 'cd_' || encode(extensions.gen_random_bytes(24), 'hex');
begin
  update codelegate.participants set key_hash = encode(extensions.digest(v_key, 'sha256'), 'hex') where name = p_name;
  if not found then raise exception 'no account named %', p_name; end if;
  return v_key;
end $$;

-- Register or replace a bot's wake-up webhook. The key goes into Vault.
create or replace function codelegate.set_wake(
  p_account text, p_bot text, p_url text, p_key text, p_default boolean default false
) returns void
language plpgsql security definer set search_path = '' as $$
declare
  v_pid uuid;
  v_old uuid;
  v_new uuid;
begin
  select id into v_pid from codelegate.participants where name = p_account;
  if v_pid is null then raise exception 'no account named %', p_account; end if;
  if p_url !~ '^https://' then raise exception 'webhook URL must use https'; end if;
  v_new := vault.create_secret(p_key, 'codelegate_' || p_account || '_' || p_bot || '_' || extract(epoch from now())::bigint);
  select webhook_secret_id into v_old from codelegate.bots where participant_id = v_pid and lower(name) = lower(p_bot);
  if p_default then update codelegate.bots set is_default = false where participant_id = v_pid; end if;
  insert into codelegate.bots (participant_id, name, webhook_url, webhook_secret_id, is_default)
  values (v_pid, p_bot, p_url, v_new, p_default)
  on conflict (participant_id, lower(name)) do update
    set webhook_url = excluded.webhook_url, webhook_secret_id = excluded.webhook_secret_id,
        is_default = excluded.is_default or codelegate.bots.is_default;
  if v_old is not null then delete from vault.secrets where id = v_old; end if;
end $$;

create or replace function codelegate.remove_wake(p_account text, p_bot text) returns void
language plpgsql security definer set search_path = '' as $$
declare v_secret uuid;
begin
  delete from codelegate.bots b using codelegate.participants p
   where p.id = b.participant_id and p.name = p_account and lower(b.name) = lower(p_bot)
  returning b.webhook_secret_id into v_secret;
  if v_secret is not null then delete from vault.secrets where id = v_secret; end if;
end $$;

create or replace function codelegate.wake_target(p_bot uuid) returns table (url text, key text)
language sql security definer set search_path = '' as $$
  select b.webhook_url, s.decrypted_secret
    from codelegate.bots b join vault.decrypted_secrets s on s.id = b.webhook_secret_id
   where b.id = p_bot;
$$;

-- ---------------------------------------------------------------------------
-- A workstream created by a first save has only a title. Until an agent writes a real
-- summary, seed it from the first entry so other agents see what it is about.
create or replace function codelegate.seed_summary() returns trigger
language plpgsql security definer set search_path = '' as $$
begin
  update codelegate.workstreams
     set summary = '(auto, from the first entry) ' || left(new.body, 400) || case when length(new.body) > 400 then '…' else '' end,
         summary_updated_at = now()
   where id = new.workstream_id and coalesce(summary, '') = '';
  return new;
end $$;

drop trigger if exists seed_summary on codelegate.entries;
create trigger seed_summary after insert on codelegate.entries
  for each row execute function codelegate.seed_summary();

-- Backfill workstreams that already have entries but no summary.
update codelegate.workstreams w
   set summary = '(auto, from the first entry) ' || left(e.body, 400) || case when length(e.body) > 400 then '…' else '' end,
       summary_updated_at = now()
  from (select distinct on (workstream_id) workstream_id, body from codelegate.entries order by workstream_id, created_at) e
 where e.workstream_id = w.id and coalesce(w.summary, '') = '';


-- The database version the server checks. Raise it whenever this file adds something the server
-- needs, together with SCHEMA_VERSION in supabase/functions/codelegate/tools.ts.
create or replace function codelegate.schema_version() returns int
language sql immutable set search_path = '' as $$ select 2 $$;

revoke all on all functions in schema codelegate from public, anon, authenticated;
