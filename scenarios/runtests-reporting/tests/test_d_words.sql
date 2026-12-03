-- Tokens inside other words are not results; SKIP is its own result (1.2.0+).
DO $$ BEGIN RAISE NOTICE 'PASSWORD and PASSPHRASE are not assertions'; END $$;
DO $$ BEGIN RAISE NOTICE '  PASS: the only real assertion'; END $$;
DO $$ BEGIN RAISE NOTICE '  SKIP: not applicable here'; END $$;
