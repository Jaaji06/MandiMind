-- Only after stopping the API. Refuses to discard any account data.
begin;
lock table public.farmer_profiles, public.mandimind_history in access exclusive mode;
do $$ begin
 if exists(select from public.farmer_profiles) or exists(select from public.mandimind_history where user_id is not null) then
  raise exception 'Account data exists. Restore a reviewed backup or prepare a data-preserving migration.';
 end if;
end $$;
drop table public.farmer_profiles;
alter table public.mandimind_history drop constraint one_history_owner, drop column user_id, alter column owner_hash set not null;
commit;
