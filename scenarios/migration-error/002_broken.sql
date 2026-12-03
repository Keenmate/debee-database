-- Fails on purpose: updateDatabase must stop here and report the failure.
select * from public.no_such_table;
select probe.log('002');
