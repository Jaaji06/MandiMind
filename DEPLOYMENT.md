# Services and deployment

The guest path works with the example files. Restart both servers after configuration changes. Rebuild a deployed frontend when changing Vite settings. Never place secrets in source control, browser variables or screenshots.

## Configuration

| Location | Name | Value or effect |
|---|---|---|
| frontend/.env | VITE_API_BASE_URL | http://127.0.0.1:8010 in development. Use your HTTPS API origin without a trailing slash in deployment. Empty uses same origin. |
| frontend/.env | VITE_SUPABASE_URL | Same HTTPS project URL as backend |
| frontend/.env | VITE_SUPABASE_PUBLISHABLE_KEY | Public browser key from the same project |
| backend/.env | CORS_ALLOWED_ORIGINS | Comma-separated exact origins without spaces or trailing slashes. Include the deployed UI. |
| backend/.env | SUPABASE_URL | HTTPS project URL |
| backend/.env | SUPABASE_SECRET_KEY | Server only. Legacy SUPABASE_SERVICE_ROLE_KEY also supported. See PHASE7.md. |
| backend/.env | SUPABASE_PUBLISHABLE_KEY | Project publishable key for verifying user sessions with Auth. |
| backend/.env | ENABLE_PERSISTENCE | true enables summary storage when both server credentials exist |
| backend/.env | ENABLE_AUTH | true enables account routes when persistence is configured |
| backend/.env | DATA_GOV_API_KEY | Unused by analysis. Only the separate sync script can use an optional provider key. |
| backend/.env | GEMINI_API_KEY, GEMINI_MODEL | Optional pair for ordering explanation labels. Set the model to one available for your project. Templates remain available. |
| backend/.env | GEOCODING_PROVIDER | photon by default, or geoapify |
| backend/.env | GEOAPIFY_API_KEY | Required for geoapify only |
| backend/.env | PHOTON_BASE_URL | https://photon.komoot.io or an approved HTTPS Photon instance, without /api |
| backend/.env | GEOCODING_TIMEOUT_SECONDS | 5 by default |
| backend/.env | GEOCODING_CACHE_TTL_SECONDS | 900 by default |
| backend/.env | GEOCODING_INTERVAL_SECONDS | Minimum interval between upstream requests per process, default 1 second. Set according to provider limits. |
| backend/.env | GEOCODING_MIN_QUERY_LENGTH | Default 3. The UI starts at three characters. Keep 3 unless adjusting the UI too. |

## Supabase setup

1. Create a development project in [Supabase](https://supabase.com/dashboard) or select an approved project. Back up any existing database first. In SQL Editor check for the original table with the following query.

~~~sql
select to_regclass('public.mandimind_history');
~~~

2. For an empty project paste and run database/001_history.sql once. Skip that file if the original table exists and matches the supplied schema. For the original schema apply database/002_farmer_accounts.sql once. Skip if version 002 is already present. Stop and reconcile custom schema differences before applying. The migrations are transactional for version 002 and require privileged SQL access.
3. Verify that both tables have row security enabled and no direct anon or authenticated grants. The backend service role controls access. Check ownership with the following query. The count must be zero.

~~~sql
select count(*) from public.mandimind_history
where (user_id is null) = (owner_hash is null);
~~~

4. In Authentication enable the Phone provider, allow new phone registrations if desired and configure an SMS provider supported by the project. Supply the provider-issued credentials and approved sender or messaging service in Supabase. Check delivery permissions for India, SMS templates, rate limits, quotas and billing. Set a numeric OTP length supported by the UI (6–10 digits). Use provider test numbers for staging where supported. Never request an OTP from a user or record codes in logs.
5. Set both server Supabase variables, ENABLE_PERSISTENCE=true and ENABLE_AUTH=true. Set the two public frontend Supabase variables. Restart. Sign in with a number you control, save a profile and analysis, and sign in on a second device. Verify the same account's records and a second account's isolation before rollout. A successful configuration flag checks settings only. It cannot verify SMS delivery.
6. For guest-only persistence leave ENABLE_AUTH=false. Disable both flags to run without a database. A failed storage operation keeps the result usable. Invalid bearer tokens are rejected. Sign out to explicitly resume guest access.

## Account deletion and rollback

Publish a support channel for the project administrator before onboarding farmers. A farmer requests deletion through that channel using the registered number. The administrator verifies control using an authenticated support flow or verified callback, confirms scope and matches the Supabase user UUID. Never collect OTPs. Delete the matching Auth user permanently in the project's Authentication user manager after confirmation. The foreign keys cascade to farmer_profiles and owned mandimind_history rows. Check both tables for that UUID and ask the farmer to sign out of remaining devices. Independent guest sessions, backups and external provider logs follow their separate retention policies. Set a local retention and purge schedule for guest summaries. Ending a tab removes browser access and does not delete stored database rows.

To roll back, stop API writes, take a backup, disable accounts, and run database/002_rollback.sql only if no account records exist. The script refuses to remove populated account tables. Otherwise plan a reviewed restore or data-preserving migration. Do not rerun 001.

## Location and privacy

Photon is a development option. For production provision Geoapify or a managed Photon service with adequate capacity. Provider choice is explicit. To switch from Geoapify to Photon change GEOCODING_PROVIDER and restart. Search sends place text, selected district and region to the configured service. Public place suggestions are cached in memory. GPS and map pins are outside this cache. Confirm district manually when results show only a taluk. Geographic limits are a bounding rectangle, not an administrative boundary survey. A selected village point is approximate. Map tiles use OpenStreetMap. The original OSRM service receives exact farm and destination points to calculate road distance. Inform users of that transfer before use. Browser GPS needs permission and HTTPS or localhost. If tiles and search fail, use GPS only when confident of the location or retry later.

## Runtime

Run a single Uvicorn worker from the project root. The analytical lock, geocoder throttle and cache are process-local. Use a reverse proxy with HTTPS and rate limits. Avoid access logs containing search text, authorization headers, request bodies or coordinates. Keep tracing of graph inputs disabled. Provide sufficient memory for Python models plus a child process. The worker timeout is 180 seconds. Set upstream timeouts above 210 seconds. Check provider capacity for public traffic, especially routing and map tiles. Storage, network and model failures must remain visible.

~~~bash
docker build -f backend/Dockerfile -t mandimind-api .
docker run --rm --env-file backend/.env -p 8010:8010 mandimind-api
~~~

For static deployment set frontend as the project root, run npm ci and npm run build, and publish dist. Hash navigation is supported. Verify /health and /api/catalog before enabling real analyses. Check dates, credentials and provider reachability when results show no options. A 409 indicates another analysis is running. A 504 is a worker timeout. Review the market and calendar data with their owners before field deployment.
