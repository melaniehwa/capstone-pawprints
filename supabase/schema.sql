-- Pawprints database setup.
-- Run in Supabase: Dashboard > SQL Editor > New query > paste > Run.
-- Safe to run again after updates: every statement is repeatable.

-- ============ 1. Milestones (used by pawprints-supabase.html) ============
create table if not exists public.milestones (
  id          uuid primary key default gen_random_uuid(),
  user_id     uuid not null default auth.uid() references auth.users(id) on delete cascade,
  author_name text,
  pet         text not null,
  species     text check (species in ('dog','cat','bird','lizard','hamster','other')),
  birth_date  date,
  type        text not null,
  title       text not null,
  date        date not null,
  weight      numeric,
  notes       text,
  photo_path  text,
  shared      boolean not null default false,
  created_at  timestamptz not null default now()
);
-- For projects created before pet types and birthdays existed: adds the columns to the existing table (does nothing if present)
alter table public.milestones add column if not exists species text
  check (species in ('dog','cat','bird','lizard','hamster','other'));

alter table public.milestones add column if not exists birth_date date;

create index if not exists milestones_user_idx   on public.milestones (user_id);
create index if not exists milestones_shared_idx on public.milestones (shared) where shared;

-- Table access. Row Level Security (below) decides WHICH rows a user can touch; GRANT decides whether the
-- signed-in role may use the table at all. Without it Supabase answers "permission denied for table milestones".
grant usage on schema public to authenticated;
grant select, insert, update, delete on public.milestones to authenticated;

alter table public.milestones enable row level security;

-- Read: your own posts, plus anyone's posts marked shared
drop policy if exists "read own or shared" on public.milestones;
create policy "read own or shared" on public.milestones
  for select to authenticated using (auth.uid() = user_id or shared);

-- Write: only your own rows
drop policy if exists "insert own" on public.milestones;
create policy "insert own" on public.milestones
  for insert to authenticated with check (auth.uid() = user_id);
drop policy if exists "update own" on public.milestones;
create policy "update own" on public.milestones
  for update to authenticated using (auth.uid() = user_id) with check (auth.uid() = user_id);
drop policy if exists "delete own" on public.milestones;
create policy "delete own" on public.milestones
  for delete to authenticated using (auth.uid() = user_id);

-- ============ 2. AI helper usage (used by main.py AND the ai-vet edge function) ============
-- One row per question. Both backends count a user's rows from the last hour against AI_REQUESTS_PER_HOUR.
create table if not exists public.ai_usage (
  id         bigint generated always as identity primary key,
  user_id    uuid not null default auth.uid() references auth.users(id) on delete cascade,
  created_at timestamptz not null default now()
);
create index if not exists ai_usage_user_time_idx on public.ai_usage (user_id, created_at desc);

grant select, insert on public.ai_usage to authenticated;   -- no update/delete: users cannot erase their usage

alter table public.ai_usage enable row level security;

drop policy if exists "read own usage" on public.ai_usage;
create policy "read own usage" on public.ai_usage
  for select to authenticated using (auth.uid() = user_id);
drop policy if exists "log own usage" on public.ai_usage;
create policy "log own usage" on public.ai_usage
  for insert to authenticated with check (auth.uid() = user_id);
-- No update or delete policy on purpose: users cannot erase their own usage to dodge the limit.

-- ============ 3. Photos (bucket name must match BUCKET in pawprints-supabase.html) ============
-- Public-read bucket; each user can only write inside their own folder (<user_id>/...).
insert into storage.buckets (id, name, public) values ('pet-photos', 'pet-photos', true)
  on conflict (id) do nothing;

drop policy if exists "upload to own folder" on storage.objects;
create policy "upload to own folder" on storage.objects
  for insert to authenticated
  with check (bucket_id = 'pet-photos' and (storage.foldername(name))[1] = auth.uid()::text);
drop policy if exists "delete own photos" on storage.objects;
create policy "delete own photos" on storage.objects
  for delete to authenticated
  using (bucket_id = 'pet-photos' and (storage.foldername(name))[1] = auth.uid()::text);

-- Make the API pick up the new tables and grants immediately
notify pgrst, 'reload schema';
