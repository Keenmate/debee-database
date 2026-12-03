DO $$
BEGIN
	PERFORM pg_temp.assert_true(to_regprocedure('pg_temp.fixture_value()') is null, 'shared setup not inherited');
	INSERT INTO thing (note) VALUES ('none');
	PERFORM pg_temp.pass('inherit_setup false drops the shared setup, isolation none commits');
END $$;
