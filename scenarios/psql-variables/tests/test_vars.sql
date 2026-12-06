select pg_temp.assert_true(:'APPROLE' = 'probe_app' and :'DBDESTDB' = current_database(), 'psql variables in a test');
select pg_temp.pass('psql variables in a test');
