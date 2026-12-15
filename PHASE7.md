# MandiMind • Phase 7 • 14 December 2026

Stop both servers. Use the small patch on top of the cumulative Phase 6 installation. The cumulative Phase 7 archive is for the original MandiMind-Daily root. Both merge into the directory containing run_app.ps1. Back up locally changed source files before merging. Keep .env files private and out of shared ZIPs. No dependency changes or retraining.

## Supabase dashboard

Use the same project for the URL, publishable key, server secret and database. A project secret starts with sb_secret_. Do not use a JWT signing secret, database password or Twilio token. The helper also accepts the legacy anon and matching service_role JWT. Never put a secret key in frontend files. Rotate any exposed keys.

In SQL Editor run database/phase7_check.sql. Expect two rows, RLS true, both direct client access columns false, backend grants and user_id true. Do not run migrations again on a matching project. For a brand-new database only, run database/001_history.sql followed by database/002_farmer_accounts.sql. For a matching original history-only schema run 002 only. Investigate partial schemas before editing. Keep RLS enabled. The backend verifies user tokens and restricts rows to that user. Guest summaries use a separate hashed session identifier.

In Authentication > Providers > Phone, verify phone authentication and phone confirmations are enabled. For development use Test Phone Numbers and OTPs with a dedicated test identity, country code 91 followed by ten digits starting 6–9, then = and a private six-digit code. Do not include + in this dashboard test entry. The app adds +91 to the ten local digits. Do not configure a real person's number as a fixed-code test login. Remove all test pairs before production. Check new signups are allowed for new farmers. Real SMS requires an active SMS provider and valid sender settings. For Twilio use the actual Account SID, Auth Token and Messaging Service SID in Supabase only. Check sender restrictions and destination eligibility before testing real delivery.

## Local PowerShell

    Set-Location "$HOME\Downloads\MandiMind-Daily\MandiMind"
    .\.venv\Scripts\python.exe .\setup_farm.py
    powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\run_app.ps1

The helper validates the project URL format and asks for the two keys without echoing them. It calls only the specified hosted project, checks the public Auth settings, probes table columns with limit zero and checks that anonymous reads are denied. It writes settings after checks pass. It does not run SQL, send OTPs or write database rows. To recheck existing settings run .\.venv\Scripts\python.exe .\setup_farm.py --check

Backend settings are SUPABASE_URL, SUPABASE_PUBLISHABLE_KEY, SUPABASE_SECRET_KEY, ENABLE_AUTH=true and ENABLE_PERSISTENCE=true. The helper clears the redundant legacy SUPABASE_SERVICE_ROLE_KEY entry. Frontend settings are VITE_SUPABASE_URL and VITE_SUPABASE_PUBLISHABLE_KEY. Existing unrelated values remain. Environment overrides, including frontend/.env.local, may take precedence. Restart both servers after any changes. The helper is for local hosted Supabase projects. Do not share backups that include .env.

Check http://127.0.0.1:8010/api/config for accounts true. This checks local flags only. Open My farm, request the test code and enter the configured OTP. Save a profile, run an analysis, sign out, sign back in and verify profile and history. Verify a different account cannot see those records. An entry created as a guest stays separate. Real provider delivery, live database writes and Windows execution require local verification.

## Release checks

The main recommendation omits the historical fallback notice and long-gap sentence, including in the main decision explanation. Risk details keep diagnostic flags collapsed by mandi. High-risk and inconclusive-risk warnings, price dates, interval coverage and eligibility checks remain. Forecast-specific caveats are available on the forecast tab. The new account state check distinguishes backend, frontend and connection issues.

34 backend tests passed with mocked external calls, along with the production build (existing bundle-size warning) and English/Kannada server-render checks for the recommendation, risk disclosure and sign-in states. Interactive OTP delivery was not tested. The Phase 6 verifier passed on all 112 series with unchanged price and eligibility results. Historical prediction intervals achieved 79.6% coverage on the earlier snapshot against a 90% target. No experimental replacement was promoted. Only one Phase 4 series with adequate matched test quotes beat both baselines, and new independent prices remain necessary to check generalization. The 152 uncovered combinations still do not meet training criteria.
