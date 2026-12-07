-- debee:investigation Checks
-- debee:mask email

-- debee:step totals
-- debee:description Every item counted; the step's settings on lines of their own
-- debee:metric
-- debee:repeat 2
-- debee:expect items         warn<100  bad<10
-- debee:expect n_sum         bad>900
-- debee:expect duration_ms   bad>10min
-- debee:expect nothing_here  bad=0
select count(*) as items, sum(n) as n_sum from probe.items;

-- debee:step empty-list
-- debee:expect rows  warn>0
select id from probe.items where n < 0;

-- debee:step not-empty
-- debee:expect rows  warn>0
select id from probe.items where n = 3 limit 2;

-- debee:foreach n in 0, 1
-- debee:step per-n
-- debee:expect items  warn>42  bad>50
select count(*) as items from probe.items where n = :n;
-- debee:end
