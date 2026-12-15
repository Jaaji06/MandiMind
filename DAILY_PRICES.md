## CSV-only analysis update for Member 2

Stop both servers. Back up locally edited source files and expand MandiMind-CSV-Update.zip directly into the Member 2 project root. No environment changes, migrations, or task registration required. The patch contains no master CSV or local credentials.

Analysis and Market insights read market_intelligence/data/combined_mandi_master.csv. DAILY_CSV means a valid record dated today in India. Earlier dates remain historical and may support eligible forecasts. Keep the computer on India time. No price provider is contacted by interactive analysis. Routing, geocoding and account services are separate. The optional scheduled updater still downloads external observations. If no network source is wanted, disable the scheduled task and supply a complete master CSV manually, preserving its columns, historical rows and DD/MM/YYYY dates. Do not replace it with a single day. The default 23:45 task can supply observations too late for daytime sales. Run the sync manually after publication if needed.

# MandiMind daily price integration · 14 December 2026

The full ZIP is based on the redesigned app. The small update ZIP is for an existing unmodified redesign. It excludes all .env files, databases, dependencies and trained models. Keep your local .env files private.

## Existing installation on Windows

Stop both servers and back up your existing project. Compare any files you changed locally before replacing them. In particular, preserve any newer local CSV rows. Extract the update into a temporary folder, then copy the contents inside its MandiMind folder into your existing MandiMind folder. Merge directories. Do not replace entire directories or nest MandiMind inside itself. No Supabase migration or new dependency is required. Open PowerShell in the root containing run_app.ps1.

~~~powershell
.\.venv\Scripts\python.exe -B market_intelligence\src\live_prices.py
~~~

A count of zero new market days is normal if all supplied market dates already exist. A failed feed produces a nonzero exit and leaves the CSV in place. Start the application as before. Open Market insights, select Tomato and All districts, and look for Ramanagara APMC. The supplied master groups that mandi under Bengaluru. Its latest bundled observation was ₹2,000 per quintal on 13 December 2026. Reload the screen after updates.

## Choose one automatic refresh strategy

- Windows local copy. With your laptop in India time, open PowerShell at the project root and run the following once. It registers a task for 11:45 pm local time with missed-run handling. The signed-in account needs permission to create scheduled tasks and the machine must have internet access. This script has not been run on a Windows computer here.

~~~powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\schedule_prices.ps1
Get-ScheduledTaskInfo -TaskName "MandiMind Daily Prices"
~~~

To remove the task run Unregister-ScheduledTask -TaskName "MandiMind Daily Prices". If you move the project remove and re-register the task.

- Shared repository. Have the repository owner review the changes and place the workflow in .github/workflows on the default branch. Enable Actions and permit its token to write the master CSV. Run Daily Mandi Price Sync manually once and inspect the output. The schedule targets 18:30 UTC (midnight India time). GitHub can delay scheduled runs. Pull the latest CSV or redeploy the backend to refresh a separate working copy. No remote repository, machine schedule or deployment was changed by packaging these files. Avoid competing writers on one CSV.

## Data and limitations

Render is the primary online API at https://mandi-api.onrender.com/v1/prices, queried for Karnataka. DATA_GOV_API_KEY is optional and may stay empty. The standalone script reads environment variables or the project-root .env via python-dotenv. The GitHub workflow uses the optional repository secret. The FastAPI worker inherits backend/.env.

In the captured feed the requested limit of 1,000 returned 200 raw rows. Only 48 grouped observations matched the project's crops. Treat this as a partial snapshot. No guarantee of all crops, backfill for missed days, or updates before markets close. The updater appends new commodity, district, market and date combinations, skips already stored days and never silently revises prior prices. Review corrections separately. Min and max use available values. The modal value uses the median across the returned varieties, following Member 1's method.

Use the repaired CSV and script together. In the branch, 42,944 original records had different dates after comparing with the day-first baseline. Swapping ambiguous month and day components recovered all 120,694 original rows. The repaired master keeps these rows intact and adds 39 for 12 December and 9 for 13 December, independently matched to the Render response. Dates in the master retain DD/MM/YYYY. Future syncs parse ISO and day-first inputs explicitly. There is a gap between 24 November and 12 December. Do not fill it with invented prices.

