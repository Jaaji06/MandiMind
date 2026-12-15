# MandiMind | Phase 12 presentation audit
15 December 2026 · Karnataka · Member 2

**Decision — Ready for a controlled demonstration. Rehearse live data separately.** The audited copy combines MandiMind Daily, Through Phase 7, Phase 9 (including 8) and Phase 11 (including 10). A teammate's local changes and newer observations may change these findings. No production logic or source datasets were edited.

## What to show in three minutes

1. Start with the problem. A higher quote can leave the farmer with less money after transport. Show the controlled comparison below.
2. Open /#/demo and select Lower-risk alternative. Explain the recommended mandi, return after costs, next-best choice and trade-off. Open Expenses, Risk and Price forecast. Mention the simulation label.
3. Open the farmer mascot. Ask “Why should I wait?” and switch to Kannada. Suggested questions work locally. With the optional toggle Gemini classifies typed questions. The app supplies the figures. Avoid claiming that Gemini predicts prices.
4. Run No eligible market. Explain why historical records alone cannot justify travel. Show Sell immediately, Wait and sell or Wider search if asked.
5. If today's preflight passes, run a real analysis with the farmer location selected on the map. The first rehearsal candidate is maize near Laxmeshwar APMC in Gadag. Use a clearly identified example location and realistic costs. Laxmeshwar's coordinates are marked verified, its schedule remains provisional and an eligible forecast cannot guarantee a route, profitable sale or winning rank. Ron also had medium-risk actionable maize but its coordinate entry is incomplete. Ranebennur and Mundargi maize had three unobserved expected sessions and were not actionable on this run. Do not reuse yesterday's screenshot as today's result.

## Evidence for the slides

The supplied master has 120,742 observations across 13 crops through 13 December. It contains no observations from 25 November through 11 December, 39 rows on 12 December and nine on 13 December. There are no same-day prices for 15 December. The application reads CSV prices. The scheduled updater still needs an external feed. Confirm the source was updated even when Windows reports a successful task.

The active catalogue covers 12 crops. Sweet Potato appears in the price data but its Belagavi series is marked ineligible in the training catalogue. There are 112 crop–market series with seven forecast steps each (784 outputs). Forecast dates follow provisional trading sessions. 12 actionable, 96 stale and four recent but non-actionable. Among all 112 risk assessments, 99 high, 13 medium and zero low. Among the 12 actionable, ten high and two medium. See phase12/snapshot/actionable.csv. Never force the risk to medium.

**Model evaluation.** The training code compares development MAE for each series and selects XGBoost only when its error is lower. The other model repeats the last observed price. The deployed selection contains 37 XGBoost and 75 Naive series. Recalculated from 22,086 archived holdout predictions across series, ranging from 19 December 2022 to 24 November 2026. Series have different test windows. Each observation has equal weight. MAE and RMSE use the recorded price units, normally ₹ per quintal. High-priced crops influence pooled absolute errors. MAPE is a percentage error.

| Method | MAE | RMSE | MAPE |
| --- | ---: | ---: | ---: |
| Deployed per-series choice | 1,391.16 | 4,463.76 | 26.66% |
| Always Naive | 1,405.20 | 4,616.12 | 26.53% |
| Always XGBoost | 1,296.79 | 3,324.96 | 25.51% |

The deployed choice cut pooled MAE by about 1% against Naive but had slightly higher MAPE. Against Naive its series MAE was lower on 19, higher on 18 and equal on 75. Always-XGBoost had the lowest pooled errors here. Maize alone favoured Naive on MAE (278.84 versus 292.34 deployed and 320.56 XGBoost). Retain the development-selected models for the presentation. Evaluate changes on new time windows before switching. This is a historical reanalysis. It does not establish future accuracy, seven-step accuracy or realised profit. Interface passes measure functioning code.

**Controlled example using the real decision engine.** Two simulated quotes dated 14 December on routes of 1.3 km to Ramanagara (₹3,600/q) and 11.12 km to Channapatna (₹3,650/q). Transport ₹500 plus ₹15/km, existing spoilage 2%, handling ₹5/q, other costs ₹100, no storage. At 1 q the farther market earns ₹49 extra after spoilage but costs ₹147.30 more to reach. Ramanagara leaves ₹2,903.50 against ₹2,805.20, a ₹98.30 advantage. At 5 q and 10 q Channapatna wins and the gain over highest quote is zero. This illustrates why quantity matters. No claim of actual farmer savings.

## Verification and remaining work

- All 43 backend tests passed after aligning the two simulated clocks in test_daily_prices.py. Both the price adapter and insights endpoint now see the same fixture day. Production date rules are unchanged.
- Forecast, risk and combined batch checks each passed 112/112. Calendar smoke checks covered 51 markets. Five standalone optimisation modules completed successfully (recommendation, spoilage, selling time, search orchestrator, risk integration).
- Vite production build and separate TypeScript test check passed with Node 24 types. Large bundle warnings remain. Chromium passed nine regular tests, including the new assistant test. The tenth passed separately using simulated OTP and profile endpoints. The tests now target the visible low-risk heading and scoped warnings and costs. The test suite does not certify real SMS or writes.
- 74 provisional schedules, 53 weekday mismatches and six missing listings. Of 75 nonempty coordinate records, 61 marked verified, three needing confirmation and 11 malformed. Dataset owner should confirm actual hours, yard pins, contact details and closed markets.
- Verify Windows schedule, actual SMS, Supabase profile/history isolation across two accounts, live Gemini, geocoder, physical GPS, real routes and production configuration separately. Keep keys out of slides and ZIPs. Use guest mode and labelled simulations if live services fail.

## Reproduce in PowerShell

Use a separate copy of your Phase 11 project if you need to preserve existing generated reports. The ZIP replaces three test files. Merge separate team edits first. No new credentials are required for offline scoring. Run from the folder containing run_app.ps1. This assumes the working parent Python environment used by Member 2.

~~~powershell
$py = (Resolve-Path ..\.venv\Scripts\python.exe).Path
& $py --version
Get-ScheduledTaskInfo -TaskName "MandiMind Daily Prices"
(Get-ScheduledTask -TaskName "MandiMind Daily Prices").Actions | Format-List Execute,Arguments,WorkingDirectory
& $py -m unittest discover -s backend -t .
foreach ($name in "test_calendar_integration","test_forecasting_interface","test_risk_assessment_batch","test_combined_agent_interface","review_inputs") {
    & $py -m "agents.price_forecasting.training.$name"
    if ($LASTEXITCODE -ne 0) { throw "Failed $name" }
}
& $py audit_phase12.py
foreach ($name in "test_recommendation_engine","test_spoilage_calculator","test_selling_time_optimizer","test_search_orchestrator","test_risk_integration") {
    & $py -m "profit_optimisation.$name"
}
Push-Location frontend
npm.cmd install --save-dev @types/node@24
npm.cmd run build
npx.cmd playwright install chromium
Pop-Location
~~~

Check that the scheduled task targets this project copy, not the previous Downloads folder. The audit script writes phase12/current, preserving phase12/snapshot. Run the batch checks first because the audit reads their saved outputs. Use DAILY_PRICES.md for updating the master after backing it up. The scheduled run at 23:45 may be too late for daytime offers.

With no other server on port 8010, start the backend in the first terminal.

~~~powershell
& ..\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8010 --workers 1
~~~

In a second terminal from the project folder start the frontend. In a third run the tests.

~~~powershell
npm.cmd --prefix frontend run dev -- --host 127.0.0.1 --port 5173 --strictPort
~~~

~~~powershell
Set-Location frontend
npx.cmd playwright test
~~~

For the separate mock login check stop Vite first. In a new PowerShell terminal under frontend run the following. Close this terminal after testing and restart Vite normally. Never put these dummy credentials in .env.

~~~powershell
$env:VITE_SUPABASE_URL="https://example.invalid"
$env:VITE_SUPABASE_PUBLISHABLE_KEY="sb_publishable_fixture"
npm.cmd run dev -- --host 127.0.0.1 --port 5173 --strictPort
~~~

In a separate temporary terminal under frontend run the following.

~~~powershell
$env:MM_AUTH_FIXTURE="1"
npx.cmd playwright test flows.spec.ts -g "SDK OTP"
~~~
