begin;
alter table public.mandimind_history
  add column user_id uuid references auth.users(id) on delete cascade,
  alter column owner_hash drop not null,
  add constraint one_history_owner check ((user_id is null) <> (owner_hash is null));
create index mandimind_user_time on public.mandimind_history(user_id, created_at desc)
  where user_id is not null;
create table public.farmer_profiles (
 user_id uuid primary key references auth.users(id) on delete cascade,
 farmer_name text not null default '' check(length(farmer_name)<=80),
 preferred_language text not null default 'en' check(preferred_language in ('en','kn')),
 district text not null default '' check(length(district)<=100),
 village text not null default '' check(length(village)<=120),
 latitude double precision, longitude double precision,
 location_consent boolean not null default false,
 created_at timestamptz not null default now(), updated_at timestamptz not null default now(),
 check ((not location_consent and latitude is null and longitude is null) or
 (location_consent and latitude is not null and longitude is not null
 and latitude between 11.4 and 18.6 and longitude between 74 and 78.7
 and length(trim(district))>0 and length(trim(village))>0))
);
alter table public.farmer_profiles enable row level security;
revoke all on public.farmer_profiles from public, anon, authenticated;
grant select, insert, update on public.farmer_profiles to service_role;
commit;
