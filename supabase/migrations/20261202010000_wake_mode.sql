-- Per-account wake-up setting: the trade-off between background runs (tokens)
-- and how quickly the agent picks up tasks.
--   never  : tasks always wait until the agent next uses codelegate (zero background runs)
--   urgent : only tasks marked urgent wake the owning bot (default)
--   always : every task wakes the owning bot (fastest, one run per task)
alter table codelegate.participants
  add column wake_mode text not null default 'urgent' check (wake_mode in ('never', 'urgent', 'always'));
