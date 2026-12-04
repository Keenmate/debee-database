select * from public.start_version_update('4', 'Schema move');
create schema legacy;
create table legacy.note(id int);
alter schema legacy rename to archive;
alter table archive.note add column body text;

-- debee:ignore scratch table for the data copy
create table app.scratch(id int);

-- debee:renamed-from app.typo_old
create table app.typo(id int);
-- debee:continues app.never_was
create table app.orphan(id int);
select * from public.stop_version_update('4');
