DO $$ BEGIN RAISE NOTICE '  PASS: before the failure'; END $$;
DO $$ BEGIN RAISE EXCEPTION '  FAIL: deliberate'; END $$;
