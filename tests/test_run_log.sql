-- Runs after fullService: pre-update, the three migrations and post-update each ran once, in order.
DO $$
DECLARE
	__steps text;
BEGIN
	select string_agg(step, ',' order by id) into __steps from probe.run_log;

	if __steps is distinct from 'pre,001,002,003,post' then
		RAISE EXCEPTION '  FAIL: run log is %, expected pre,001,002,003,post', __steps;
	end if;

	RAISE NOTICE '  PASS: pre-update, migrations and post-update ran once, in order';
END $$;
