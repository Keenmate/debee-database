DO $$
DECLARE
	__code text;
BEGIN
	select i.code into __code
	from public.item i
	where i.item_id = current_setting('test_items.item_id')::int;

	if __code is distinct from 'TEST_ITEM_ONE' then
		RAISE EXCEPTION '  FAIL: code is %, expected TEST_ITEM_ONE', __code;
	end if;

	RAISE NOTICE '  PASS: add_item stores the item and derives its code';
END $$;
