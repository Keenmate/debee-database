DO $$
BEGIN
	PERFORM pg_temp.assert_eq(pg_temp.ctx_int('popup_id'), 7, 'setup ran before the selected file');
	PERFORM pg_temp.pass('popup crud update');
END $$;
