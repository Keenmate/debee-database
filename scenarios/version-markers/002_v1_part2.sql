alter table app.item add column name text;
select * from public.stop_version_update('1');
create table app.outside(id int);  -- after the stop: in no version
