create table public.mandimind_history (
 id uuid primary key,
 created_at timestamptz not null default now(),
 owner_hash text not null check(length(owner_hash)=64),
 summary jsonb not null
);
create index mandimind_session_time on public.mandimind_history(owner_hash,created_at desc);
alter table public.mandimind_history enable row level security;
-- Default deny all client roles. The service role bypasses RLS.
revoke all on public.mandimind_history from public, anon, authenticated;
grant select,insert on public.mandimind_history to service_role;
