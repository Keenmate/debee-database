/*
 * Auth functions
 * create table auth.commented_out(id int);
 */
set search_path = "$user", internal, public;

create table unqualified_goes_to_internal(id int);

-- name on the next line, overloads by argument types
create or replace function
    auth.get_user(_user_id int) returns text language sql as $$ select 'v1' $$;

create or replace function auth.get_user(_user_id integer) returns text
    language plpgsql
as $body$
begin
    create temp table __work(id int);   -- inside a body: not a database object
    drop table if exists auth.user_info; -- inside a body: runs only when called
    return 'v2;';
end
$body$;

create or replace function auth.get_user(_user_id int4, _username varchar(100) default 'x;y') returns text
    language sql as $$ select 'v3' $$;

create table "Quoted Name"(id int);
create table Auth.Mixed_Case(id int);
create temp table session_only(id int);
