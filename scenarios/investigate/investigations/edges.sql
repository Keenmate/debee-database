-- debee:investigation Edges
-- debee:param emails = a@example.com, b@example.com
-- debee:mask email

-- debee:foreach code
select * from (values ('Acme Corp', 'first' || chr(10) || 'second'), ('Acme_Corp', 'x')) as t(code, note);

-- debee:step echo-note
select :'note' as note, length(:'note') as len;
-- debee:end

-- debee:foreach email in :emails
-- debee:step who
select :'email' as email;
-- debee:end

-- debee:step needs-writes  writes required
delete from probe.scratch where false;

-- debee:step never
select 1;
