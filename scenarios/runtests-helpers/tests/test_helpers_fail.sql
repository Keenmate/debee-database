-- Every statement fails exactly once: 15 FAIL lines, no PASS, no ERROR.
select pg_temp.assert_eq(1, 2, 'eq');
select pg_temp.assert_ne(1, 1, 'ne');
select pg_temp.assert_true(false, 'true');
select pg_temp.assert_true(null, 'true with null');
select pg_temp.assert_false(true, 'false');
select pg_temp.assert_null(1, 'null');
select pg_temp.assert_not_null(null::int, 'not null');
select pg_temp.assert_count('select 1', 2, 'count');
select pg_temp.assert_raises('select 1', '22012', 'nothing raised');
select pg_temp.assert_raises('select 1/0', '23505', 'wrong sqlstate');
select pg_temp.assert_raises('select pg_temp.fail(''inner'')', '22012', 'a FAIL inside is not swallowed');
select pg_temp.assert_not_raises('select 1/0', 'raised');
select pg_temp.ctx_get('missing_key');
select pg_temp.fail('explicit');
-- The CONTEXT lines echo this statement, PASS included; they must not count.
DO $$ BEGIN PERFORM pg_temp.assert_true(false, 'PASS in a message is not a PASS'); END $$;
