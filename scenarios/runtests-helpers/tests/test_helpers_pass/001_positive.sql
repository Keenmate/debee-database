DO $$
BEGIN
	PERFORM pg_temp.assert_eq(1, 1::bigint, 'int vs bigint');
	PERFORM pg_temp.assert_eq('a'::text, 'a', 'text');
	PERFORM pg_temp.assert_eq(null::int, null, 'null equals null');
	PERFORM pg_temp.assert_ne(1, 2, 'ne');
	PERFORM pg_temp.assert_true(true, 'true');
	PERFORM pg_temp.assert_false(false, 'false');
	PERFORM pg_temp.assert_null(null::text, 'null');
	PERFORM pg_temp.assert_not_null(1, 'not null');
	PERFORM pg_temp.assert_count('select generate_series(1, 3)', 3, 'count');
	PERFORM pg_temp.assert_raises('select 1/0', '22012', 'division by zero');
	PERFORM pg_temp.assert_raises('select 1/0', null, 'any error');
	PERFORM pg_temp.assert_not_raises('select 1', 'no error');
	PERFORM pg_temp.pass('all positive assertions hold');
END $$;
