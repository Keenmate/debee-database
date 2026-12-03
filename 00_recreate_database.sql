-- Recreates the target database plus the probe log that every migration, pre/post script
-- and scenario writes to. The name comes from DBDESTDB, which debee exports before it runs
-- psql (\getenv needs psql 15+). Named 00_ (two digits) so updateDatabase never picks it up.
\set ON_ERROR_STOP on
\getenv db_name DBDESTDB
\if :{?db_name}
\else
	\echo 'DBDESTDB is not set'
	select 1 / 0;
\endif

select pg_terminate_backend(pid)
from pg_stat_activity
where datname = :'db_name'
	and pid <> pg_backend_pid();

drop database if exists :"db_name";
create database :"db_name";

\connect :"db_name"

create schema probe;

create table probe.run_log
(
	id        serial primary key,
	step      text        not null,
	logged_at timestamptz not null default clock_timestamp()
);

-- select probe.log('001'); in every file debee runs, so checks can assert what ran and in which order
create function probe.log(_step text) returns void
	language sql
as
$$
insert into probe.run_log (step)
values (_step)
$$;
