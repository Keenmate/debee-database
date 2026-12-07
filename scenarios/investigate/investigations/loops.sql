-- debee:investigation Loops
-- debee:param groups = 4, 5
-- debee:mask email

-- debee:step before
select count(*) as items from probe.items;

-- debee:foreach group
select n, min(email) as email from probe.items where n < 3 group by n order by n;

-- debee:step count  metric
select count(*) as items from probe.items where n = :n;

-- debee:step not-for-1  required
select 1 / (:n - 1) as x;

-- debee:step uses-the-row
select :'email' as email, :n as n;
-- debee:end

-- debee:foreach n in :groups
-- debee:step listed  metric
select count(*) as items from probe.items where n = :n;
-- debee:end

-- debee:step after
select 'done' as result;
