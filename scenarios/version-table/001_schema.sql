create schema auth;
create table auth.user_info(user_id int primary key, username text);
create index ix_user_info_username on auth.user_info(username);
create function auth.calculate_user_info() returns trigger language plpgsql as $$ begin return new; end $$;
create trigger trg_auth_user_info_calculate before insert on auth.user_info
    for each row execute function auth.calculate_user_info();
