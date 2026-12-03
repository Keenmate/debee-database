DO $$
BEGIN
	PERFORM set_config('test_items.item_id', public.add_item('test item one')::text, false);
	RAISE NOTICE 'SETUP: one item added';
END $$;
