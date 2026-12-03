DO $$
BEGIN
	PERFORM pg_temp.assert_eq(pg_temp.ctx_int('id'), 42, 'ctx_int');
	PERFORM pg_temp.assert_eq(pg_temp.ctx_bigint('id'), 42::bigint, 'ctx_bigint');
	PERFORM pg_temp.assert_true(pg_temp.ctx_bool('flag'), 'ctx_bool');
	PERFORM pg_temp.assert_eq(pg_temp.ctx_date('day'), date '2026-12-03', 'ctx_date');
	PERFORM pg_temp.assert_eq(pg_temp.ctx_jsonb('doc') ->> 'a', '1', 'ctx_jsonb');
	PERFORM pg_temp.assert_eq(pg_temp.ctx_get('name'), 'debee', 'ctx_get');
	PERFORM pg_temp.pass('context set in 000_setup is readable in 002');
END $$;
