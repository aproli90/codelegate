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

revoke all on function codelegate.seed_summary() from public, anon, authenticated;
