create function public.add_item(_name text) returns int
	language sql
as
$$
insert into public.item (name)
values (_name)
returning item_id
$$;

select probe.log('003');
