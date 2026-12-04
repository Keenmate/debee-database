alter table auth.user_info add column late text;
create index calculate_user_info on auth.user_info(late);  -- same name as the function: ambiguous
