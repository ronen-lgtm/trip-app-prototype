-- Trip app: one-time setup. Paste all of this in Supabase > SQL Editor > New query > Run.
create table if not exists public.docs (
  col  text not null,
  id   text not null,
  data jsonb not null default '{}'::jsonb,
  at   timestamptz not null default now(),
  primary key (col, id)
);
alter table public.docs enable row level security;
drop policy if exists docs_read on public.docs;
drop policy if exists docs_ins on public.docs;
drop policy if exists docs_upd on public.docs;
drop policy if exists docs_del on public.docs;
create policy docs_read on public.docs for select to anon, authenticated using (true);
create policy docs_ins  on public.docs for insert to anon, authenticated with check (col <> 'meta' and length(id) <= 80 and pg_column_size(data) < 400000);
create policy docs_upd  on public.docs for update to anon, authenticated using (col <> 'meta') with check (col <> 'meta' and pg_column_size(data) < 400000);
create policy docs_del  on public.docs for delete to anon, authenticated using (col <> 'meta');
grant select, insert, update, delete on public.docs to anon, authenticated;

-- owner secret for the "meta" collection (admin settings): only a hash, never readable
create table if not exists public.meta_owner (k int primary key default 1, h text not null);
alter table public.meta_owner enable row level security;

create or replace function public.put_meta(p_id text, p_data jsonb, p_tok text) returns void
language plpgsql security definer set search_path = public as $$
declare hh text := encode(sha256(convert_to(coalesce(p_tok,''),'UTF8')),'hex');
begin
  if coalesce(p_tok,'') = '' then raise exception 'denied'; end if;
  if not exists (select 1 from meta_owner) then insert into meta_owner(k,h) values (1,hh);
  elsif (select h from meta_owner where k=1) <> hh then raise exception 'denied'; end if;
  insert into docs(col,id,data,at) values ('meta',p_id,p_data,now())
  on conflict (col,id) do update set data = excluded.data, at = now();
end $$;

create or replace function public.del_meta(p_id text, p_tok text) returns void
language plpgsql security definer set search_path = public as $$
begin
  if not exists (select 1 from meta_owner where k=1 and h = encode(sha256(convert_to(coalesce(p_tok,''),'UTF8')),'hex')) then raise exception 'denied'; end if;
  delete from docs where col='meta' and id=p_id;
end $$;

create or replace function public.set_meta_tok(p_old text, p_new text) returns void
language plpgsql security definer set search_path = public as $$
begin
  if coalesce(p_new,'') = '' then raise exception 'denied'; end if;
  if exists (select 1 from meta_owner) and not exists (select 1 from meta_owner where k=1 and h = encode(sha256(convert_to(coalesce(p_old,''),'UTF8')),'hex')) then raise exception 'denied'; end if;
  insert into meta_owner(k,h) values (1, encode(sha256(convert_to(p_new,'UTF8')),'hex'))
  on conflict (k) do update set h = excluded.h;
end $$;

grant execute on function public.put_meta(text,jsonb,text), public.del_meta(text,text), public.set_meta_tok(text,text) to anon, authenticated;

-- live updates for everyone
do $$ begin
  alter publication supabase_realtime add table public.docs;
exception when duplicate_object then null; end $$;

-- file storage (photos, encrypted documents)
insert into storage.buckets (id, name, public, file_size_limit)
values ('assets','assets', true, 52428800)
on conflict (id) do update set public = true, file_size_limit = 52428800;
drop policy if exists assets_read on storage.objects;
drop policy if exists assets_ins on storage.objects;
drop policy if exists assets_del on storage.objects;
create policy assets_read on storage.objects for select to anon, authenticated using (bucket_id = 'assets');
create policy assets_ins  on storage.objects for insert to anon, authenticated with check (bucket_id = 'assets');
create policy assets_del  on storage.objects for delete to anon, authenticated using (bucket_id = 'assets');

-- daily backup of all data (kept 14 days, not readable from the app)
create extension if not exists pg_cron;
create table if not exists public.docs_backup (day date not null, col text not null, id text not null, data jsonb, at timestamptz, primary key (day, col, id));
alter table public.docs_backup enable row level security;
revoke all on public.docs_backup from anon, authenticated;
create or replace function public.backup_docs() returns void language sql security definer set search_path = public as $$
  delete from docs_backup where day = current_date;
  insert into docs_backup(day,col,id,data,at) select current_date, col, id, data, at from docs;
  delete from docs_backup where day < current_date - 14;
$$;
revoke execute on function public.backup_docs() from public, anon, authenticated;
select cron.schedule('trip-daily-backup', '0 1 * * *', 'select public.backup_docs()');
select public.backup_docs();

select 'ההתקנה הושלמה בהצלחה' as result;
