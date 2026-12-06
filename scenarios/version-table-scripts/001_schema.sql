create schema app;
create function app.pre_fn() returns int language sql as $$ select 1 $$;
