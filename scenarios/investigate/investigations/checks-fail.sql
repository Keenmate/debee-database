-- debee:investigation A bad check fails the run
-- debee:on-bad fail

-- debee:step count
-- debee:expect items  bad<1000
select count(*) as items from probe.items;
