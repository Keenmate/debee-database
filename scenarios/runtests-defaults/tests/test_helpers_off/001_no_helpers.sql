DO $$
BEGIN
	IF to_regprocedure('pg_temp.pass(text)') IS NULL THEN
		RAISE NOTICE '  PASS: helpers false skips the helper library';
	ELSE
		RAISE EXCEPTION '  FAIL: helpers were loaded';
	END IF;
END $$;
