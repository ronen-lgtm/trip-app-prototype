-- Only if check.py passes all "data" checks and fails "files" checks. See README.md.
drop policy if exists assets_read on storage.objects;
drop policy if exists assets_ins on storage.objects;
drop policy if exists assets_del on storage.objects;
create policy assets_read on storage.objects for select to anon, authenticated using (bucket_id = 'assets');
create policy assets_ins  on storage.objects for insert to anon, authenticated with check (bucket_id = 'assets');
create policy assets_del  on storage.objects for delete to anon, authenticated using (bucket_id = 'assets');
select 'הושלם' as result;
