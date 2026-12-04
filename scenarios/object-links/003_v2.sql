select * from public.start_version_update('2', 'Renames');
create or replace function app.create_document(_title text) returns int language sql as $$ select 2 $$;
alter table app.item add column name text;
alter table app.item rename to product;
alter table app.product add column sku text;
-- debee:continues app.get_item(integer)
create function app.get_item(_id int, _name text) returns int language sql as $$ select 2 $$;
drop function app.get_item(int);
select * from public.stop_version_update('2');
