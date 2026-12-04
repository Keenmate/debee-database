select * from start_version_update('1', 'Auth component', _component => 'auth');
create table app.user_account(id int);
select * from stop_version_update('1', 'auth');
