select * from public.start_version_update('1', 'First release');
create table app.item(id int);
create function app.get_item(_id int) returns int language sql as $$ select 1 $$;
