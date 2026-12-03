alter table public.item
	add column code text generated always as (upper(replace(name, ' ', '_'))) stored;

select probe.log('002');
