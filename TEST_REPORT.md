# Release verification · 12 December 2026

## Results

| Check | Result |
|---|---|
| Original application | 8 backend tests and 2 original Playwright journeys passed after resolving environment issues |
| New Python environment | Python 3.12, pip check clean, 17 backend tests passed |
| Fresh archive extraction | 17 backend tests passed, npm ci and TypeScript/Vite production build passed |
| Chromium Playwright | 8 passed, 0 failed in 33.4 seconds on the release copy |
| Five demo baselines | Full worker payloads compared equal for now, wait, risk, empty and expand |
| Local SQL | PGlite PostgreSQL with test Auth schema and roles passed both migrations, rollback with legacy guest, rollback refusal with account data, consent, mixed-owner rejection, authenticated-role denial and deletion cascade |
| Profit optimisation | All eight standalone test modules completed successfully, including real search |
| Calendar | 112 selected series, 51 calendars, zero catalogue/master count differences |
| Forecasting interface | 112 of 112 passed. All 112 non-actionable at test time |
| Risk assessment | 128 of 128 passed |
| Combined forecast and risk | 128 of 128 passed on full rerun after a 140-second harness timeout |
| Live Photon | Bidadi in Ramanagara taluk returned a real Karnataka town point. Earlier probes timed out or received HTTP 403. Public service reliability varies. |
| Real Tomato search | Four road-eligible markets, four forecast requests, no eligible option. No Data.gov key and stale predictions. No live risk ranking was possible for this case. |

The original Chromium launcher lacked its executable and the official browser binary download returned 403 in the execution environment. Tests ran with a packaged Chromium 158 executable. The backend proxy needed socksio, now included in the server requirements. Vite emitted bundle size warnings for the main bundle and lazy Plotly results. XGBoost warned about older saved model versions. Supplied models were not re-exported.

The backend regression test uses the actual worker, market adapter, cost calculators, forecast models and risk assessment with a fixed date and controlled external price and distance inputs. It validates ranking and cost reconciliation. The live search tests a different outcome. API contract tests also cover absent eligible markets, no profit, session hashes, template fallback and database outage. The browser exercises actual guest analysis, simulated examples, chart tabs, retry states, keyboard selection, kilograms and quintals, geocoder failure, GPS denial, mismatched expenses, language persistence and translated views. Widths checked include 360, 390, 768, 1366 and 1440 px. English and Kannada screenshots were inspected. This is not a full accessibility certification or native-speaker review.

OTP, profile and logout browser tests run the actual Supabase JS client with intercepted test responses. Auth and PostgREST backend tests use controlled HTTP replies. No paid SMS, deployed Supabase, live Gemini, live Geoapify or authenticated Data.gov call was tested. Browser GPS on physical devices, Windows startup, Docker deployment and production scaling remain unverified.

## Repeat from PowerShell

Use the setup in README.md. The backend checks are run from MandiMind with development credentials disabled.

~~~powershell
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m unittest discover -s backend -t . -v
Push-Location frontend
npm.cmd run build
npx.cmd playwright install chromium
Pop-Location
~~~

For all eight browser tests start the backend using README.md without account credentials. Start Vite in a separate test terminal with the following temporary frontend values. These values are for intercepted tests only. Do not save them in .env.

~~~powershell
cd frontend
$env:VITE_SUPABASE_URL = "https://example.invalid"
$env:VITE_SUPABASE_PUBLISHABLE_KEY = "test"
npm.cmd run dev -- --host 127.0.0.1 --strictPort
~~~

In another PowerShell window from MandiMind run

~~~powershell
cd frontend
$env:MM_AUTH_FIXTURE = "1"
npm.cmd test
~~~

Close the test terminals afterward. Without MM_AUTH_FIXTURE the dedicated SDK fixture test is skipped. If the browser is already installed, set CHROMIUM to its full executable path. The real journey needs the supplied master data and a running backend. Screenshots are written under frontend/test-results.

For the local database harness, run from the root with Node 24. It creates an in-memory database and does not connect to Supabase.

~~~powershell
npm.cmd install --prefix database --no-save --package-lock=false @electric-sql/pglite@0.6.3
node database/test_migrations.mjs
~~~

For the original analysis scripts use an isolated copy. Some training scripts write results. The following keeps those writes outside the working tree.

~~~powershell
$python = (Resolve-Path .\.venv\Scripts\python.exe).Path
$check = Join-Path $env:TEMP ("mandimind-" + [guid]::NewGuid())
New-Item -Type Directory $check | Out-Null
Copy-Item -Recurse -Path agents,market_intelligence,profit_optimisation -Destination $check
Push-Location $check
try {
  Get-ChildItem profit_optimisation\test_*.py | ForEach-Object {
    & $python -m ("profit_optimisation." + $_.BaseName)
    if ($LASTEXITCODE) { throw $_.Name }
  }
  Get-ChildItem agents\price_forecasting\training\test_*.py | ForEach-Object {
    & $python -m ("agents.price_forecasting.training." + $_.BaseName)
    if ($LASTEXITCODE) { throw $_.Name }
  }
} finally { Pop-Location }
~~~

Inspect the printed pass counts and errors. Batch scripts can take several minutes. Date, provider responses and current datasets affect results.
