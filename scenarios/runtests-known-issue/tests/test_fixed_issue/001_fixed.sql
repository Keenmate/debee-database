select pg_temp.known_issue('BUG-5', $sql$ select pg_temp.assert_eq(2, 2, 'fixed') $sql$, 'fixed meanwhile');
