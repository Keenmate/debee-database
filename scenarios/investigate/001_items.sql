create table probe.items
(
	id    int primary key,
	email text not null,
	n     int  not null
);
insert into probe.items
select i, 'user' || i || '@example.com', i % 7
from generate_series(1, 300) i;

-- temporary data an investigation may delete (a writes step)
create table probe.scratch (id int);
insert into probe.scratch values (1), (2), (3);
