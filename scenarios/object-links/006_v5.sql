select * from public.start_version_update('5', 'Arguments');
create function app.find_items(_ids int[], _since timestamp) returns int language sql as $$ select 1 $$;
drop function app.find_items(integer[], timestamp without time zone);
create procedure app.load_items(out _count int) language plpgsql as $$ begin _count := 0; end $$;
-- debee:continues app.load_items(out int)
create procedure app.import_items(out _count int) language plpgsql as $$ begin _count := 1; end $$;
do $$
begin
    create table app.import_log(id int);
end;
-- debee:replaces app.typo
$$;
create table app.moved(id int);
alter table app.moved set schema archive;
select * from public.stop_version_update('5');
