select * from public.start_version_update('3', 'Drop and create');
drop function app.create_document(text);  -- debee:continued-by app.create_personal_document
create function app.create_personal_document(_title text, _owner_id uuid) returns int
    language sql as $$ select 3 $$;

-- debee:replaces app.document_tag, app.document_category
create table app.document_label(id int);
drop table app.document_tag;
drop table app.document_category;
select * from public.stop_version_update('3');
