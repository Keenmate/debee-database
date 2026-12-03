DO $$
DECLARE
	__duplicate_accepted boolean := false;
BEGIN
	BEGIN
		PERFORM public.add_item('test item one');
		__duplicate_accepted := true;
	EXCEPTION
		WHEN unique_violation THEN NULL;
	END;

	if __duplicate_accepted then
		RAISE EXCEPTION '  FAIL: a duplicate name was accepted';
	end if;

	RAISE NOTICE '  PASS: a duplicate name raises unique_violation';
END $$;
