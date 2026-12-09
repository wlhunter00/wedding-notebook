-- Run in the dedicated notebook project. Do not put guest records in migrations.
create table public.guests (
  id uuid primary key default gen_random_uuid(),
  owner_id uuid not null default auth.uid() references auth.users(id),
  source_key text,
  section text not null check (section in ('ally', 'will', 'friends')),
  name text not null check (length(trim(name)) between 1 and 160),
  people integer not null default 1 check (people between 1 and 20),
  tier text not null default '' check (tier in ('', 'A', 'B', 'C')),
  relationship text not null default '' check (length(relationship) <= 240),
  branch text not null default '' check (length(branch) <= 160),
  notes text not null default '' check (length(notes) <= 2000),
  archived boolean not null default false,
  version integer not null default 1 check (version >= 1),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  unique(owner_id, source_key)
);

alter table public.guests enable row level security;
alter table public.guests force row level security;
revoke all on public.guests from anon, authenticated;
grant select, insert, update on public.guests to authenticated;

create policy "Read own guest list" on public.guests for select to authenticated
  using (owner_id = (select auth.uid()));
create policy "Add to own guest list" on public.guests for insert to authenticated
  with check (owner_id = (select auth.uid()));
create policy "Edit own guest list" on public.guests for update to authenticated
  using (owner_id = (select auth.uid())) with check (owner_id = (select auth.uid()));

create function public.bump_guest_version() returns trigger language plpgsql
set search_path = '' as $$
begin
  new.owner_id := old.owner_id;
  new.created_at := old.created_at;
  new.version := old.version + 1;
  new.updated_at := now();
  return new;
end;
$$;
create trigger bump_guest_version before update on public.guests
  for each row execute function public.bump_guest_version();
create index guests_owner_order on public.guests(owner_id, created_at, id);
