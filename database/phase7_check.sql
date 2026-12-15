-- Read-only diagnostic. No farmer records returned.
select c.relname as table_name, c.relrowsecurity as rls_enabled,
       has_table_privilege('anon', c.oid, 'SELECT, INSERT, UPDATE, DELETE') as anon_has_access,
       has_table_privilege('authenticated', c.oid, 'SELECT, INSERT, UPDATE, DELETE') as authenticated_has_access,
       has_table_privilege('service_role', c.oid, 'SELECT')
       and has_table_privilege('service_role', c.oid, 'INSERT')
       and (c.relname <> 'farmer_profiles' or has_table_privilege('service_role', c.oid, 'UPDATE'))
         as backend_grants_ok,
       exists(select 1 from pg_attribute a where a.attrelid=c.oid and a.attname='user_id'
          and a.atttypid='uuid'::regtype and not a.attisdropped) as user_id_ok
from pg_class c join pg_namespace n on c.relnamespace=n.oid
where n.nspname='public' and c.relname in ('mandimind_history','farmer_profiles')
order by c.relname;
