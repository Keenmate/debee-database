-- debee:investigation Item lookups
-- debee:description Exercises every kind of step.
-- debee:param who = nobody   -- overridden with --param
-- debee:param min_n = 3
-- debee:mask email
-- debee:rows 5

set search_path = probe;

-- debee:step listing
select id, email, n from items where n >= :min_n order by id

-- debee:step variables
select :'who' as who, :'APPROLE' as approle, :'DBDESTDB' = current_database() as same_db, null::text as nothing;

-- debee:step plan  explain
select count(*) from items where n = 3;

-- debee:step timing  repeat=3
select count(*) from items;

-- debee:step totals  metric
select count(*) as items, sum(n) as n_sum, 'text' as label from items;

-- debee:step broken
select * from no_such_table;

-- debee:step write-attempt
insert into scratch values (4);

-- debee:step cleanup  writes
delete from scratch;

-- debee:step vacuum  writes timeout=0
vacuum analyze items;
