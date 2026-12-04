create schema app;
create function public.start_version_update(_version text, _title text, _description text default null,
                                            _component text default 'main') returns void
    language sql as $$ select null $$;
create function public.stop_version_update(_version text, _component text default 'main') returns void
    language sql as $$ select null $$;
