alter table if exists auth.user_info add column email text;
alter table only auth.user_info add column phone text;
drop function if exists auth.get_user(integer);
create table auth.a(id int);
create table auth.b(id int);
drop table if exists auth.a, auth.b;

do $$
begin
    if not exists (select 1 from pg_tables where tablename = 'audit_log') then
        create table auth.audit_log(id int);
    else
        alter table auth.audit_log add column note text;
    end if;
    execute 'create table auth.dynamic(id int)';
end
$$;
