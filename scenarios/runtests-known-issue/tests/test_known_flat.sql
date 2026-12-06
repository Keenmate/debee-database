select pg_temp.known_issue('BUG-4', $sql$ select pg_temp.assert_true(false, 'still false') $sql$, 'flat file');
