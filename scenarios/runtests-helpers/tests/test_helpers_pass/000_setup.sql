select pg_temp.ctx_set('id', 42);
select pg_temp.ctx_set('flag', true);
select pg_temp.ctx_set('day', date '2026-12-03');
select pg_temp.ctx_set('doc', '{"a": 1}'::jsonb);
select pg_temp.ctx_set('name', 'debee'::text);
