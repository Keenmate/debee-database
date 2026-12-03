-- The suite rolls back, so this only exercises the cleanup phase.
delete from public.item where name like 'test item%';
