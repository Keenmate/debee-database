DO $$
BEGIN
	PERFORM pg_temp.assert_eq(answer(), 42, 'search_path from defaults');
	PERFORM pg_temp.pass('flat file gets search_path and helpers');
END $$;
