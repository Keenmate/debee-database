select pg_temp.pass('a normal check');

select pg_temp.known_issue('BUG-1', $sql$ select pg_temp.assert_eq(1 + 1, 3, 'math is broken') $sql$, 'adds up');

do
$$
begin
	perform pg_temp.known_issue('BUG-2', $k$ do $d$ begin perform pg_temp.fail('inside a DO block'); end $d$ $k$, 'a DO block');
end
$$;

select pg_temp.known_issue('BUG-3', $sql$ select 1 / 0 $sql$, 'an error is a known issue too');
