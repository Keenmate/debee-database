DO $$ BEGIN RAISE NOTICE '  PASS: Příliš žluťoučký kůň'; END $$;
DO $$ BEGIN RAISE EXCEPTION 'Plain search for "Vznik_ČP_AML" returned 0 results'; END $$;
