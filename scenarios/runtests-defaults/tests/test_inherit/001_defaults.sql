-- No test.json: every setting comes from tests.json defaults.
DO $$
BEGIN
	PERFORM pg_temp.assert_eq(answer(), 42, 'search_path from defaults');
	PERFORM pg_temp.assert_eq(pg_temp.fixture_value(), 7, 'shared setup from defaults');
	INSERT INTO thing (note) VALUES ('transaction');
	PERFORM pg_temp.pass('suite inherits search_path, shared setup and transaction isolation');
END $$;
