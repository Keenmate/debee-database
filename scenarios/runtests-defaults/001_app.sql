create schema debee_app;
create table debee_app.thing (note text not null);
create function debee_app.answer() returns int language sql as $$ select 42 $$;
select probe.log('001');
