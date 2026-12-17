-- Run in the Supabase SQL editor. Enable email/password auth in Supabase dashboard.
-- A separate account is required for each coach; never share passwords.
create table if not exists public.athlete_progress_backups (
  user_id uuid primary key references auth.users(id) on delete cascade,
  payload jsonb not null,
  updated_at timestamptz not null default now()
);
alter table public.athlete_progress_backups enable row level security;
revoke all on public.athlete_progress_backups from anon;
grant select, insert, update, delete on public.athlete_progress_backups to authenticated;
create policy "coach reads own backup" on public.athlete_progress_backups for select to authenticated using (auth.uid() = user_id);
create policy "coach inserts own backup" on public.athlete_progress_backups for insert to authenticated with check (auth.uid() = user_id);
create policy "coach updates own backup" on public.athlete_progress_backups for update to authenticated using (auth.uid() = user_id) with check (auth.uid() = user_id);
create policy "coach deletes own backup" on public.athlete_progress_backups for delete to authenticated using (auth.uid() = user_id);
-- Production with minors' data requires a proper data-protection assessment,
-- device controls, backups and a clear controller/processor arrangement.
