alter table public.guests
  add column first_name text,
  add column last_name text,
  add column is_child boolean,
  drop constraint guests_section_check,
  add constraint guests_section_check check (section in ('ally', 'will', 'friends', 'will_family_friends'));

create function public.sync_guest_display_name() returns trigger language plpgsql
set search_path = '' as $$
begin
  if tg_op = 'UPDATE' then
    if (new.first_name, new.last_name) is not distinct from (old.first_name, old.last_name)
      and new.name is distinct from old.name then
      new.first_name := null;
      new.last_name := null;
    end if;
  end if;
  new.first_name := nullif(btrim(new.first_name), '');
  new.last_name := nullif(btrim(new.last_name), '');
  if new.first_name is not null or new.last_name is not null then
    new.name := concat_ws(' ', new.first_name, new.last_name);
  end if;
  return new;
end;
$$;

create trigger sync_guest_display_name before insert or update on public.guests
  for each row execute function public.sync_guest_display_name();
