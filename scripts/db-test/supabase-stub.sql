-- Just enough of Supabase for the database file to run on plain Postgres (tests only).
do $$ begin create role anon; exception when duplicate_object then null; end $$;
do $$ begin create role authenticated; exception when duplicate_object then null; end $$;
create schema if not exists extensions;
create extension if not exists pgcrypto with schema extensions;
create schema if not exists storage;
create table if not exists storage.buckets (id text primary key, name text, public boolean, file_size_limit bigint);
create schema if not exists vault;
create table if not exists vault.secrets (id uuid primary key default gen_random_uuid(), secret text, name text);
create or replace function vault.create_secret(s text, n text) returns uuid language sql as
  $$ insert into vault.secrets (secret, name) values (s, n) returning id $$;
create or replace view vault.decrypted_secrets as select id, secret as decrypted_secret from vault.secrets;
