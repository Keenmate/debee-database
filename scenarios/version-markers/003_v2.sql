select *
from public.start_version_update('2',
    'Item''s names', _component := 'main');

create or replace function app.get_item(_id int) returns int language sql as $$ select 2 $$;
