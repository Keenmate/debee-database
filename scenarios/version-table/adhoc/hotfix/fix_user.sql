create or replace function auth.get_user(_user_id integer, _username text) returns text
    language sql as $$ select 'hotfix' $$;
