-- debee:investigation Resilience
-- debee:description Data that looks like psql's own output, errors with SQLSTATE, steps that end early or print
-- debee:description something else than a result. Every step is recorded and the next one runs.
-- debee:mask email

-- debee:step separators-in-data
select 'a' || chr(31) || 'b' as tricky, chr(2) as stx, null::text as nothing, 'x@y.cz' as email;

-- debee:step footer-lookalike
select '(1 row)' as x union all select '(2 rows)' union all select 'last';

-- debee:step division
select 1 / 0;

-- debee:step custom-error
do $$ begin raise exception using errcode = 'XX999', message = 'custom failure'; end $$;

-- debee:step quits
select 1 as before_quit;
\q
select 2 as after_quit;

-- debee:step other-output
\echo hello
copy (select 7) to stdout;

-- debee:step prompt
\prompt 'value: ' answer
select :'answer';

-- debee:step notices
do $$ begin for i in 1..300 loop raise notice 'notice %', i; end loop; end $$;

-- debee:step second-run-fails  repeat=3
select set_config('probe.runs', (coalesce(nullif(current_setting('probe.runs', true), ''), '0')::int + 1)::text, false);
select 1 / (2 - current_setting('probe.runs')::int) as value

-- debee:step still-running
select 'still running' as result;
