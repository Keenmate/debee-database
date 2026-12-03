create table public.item
(
	item_id    int generated always as identity primary key,
	name       text        not null unique,
	created_at timestamptz not null default now()
);

select probe.log('001');
