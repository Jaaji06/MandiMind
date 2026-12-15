# MandiMind Member 2 review • 14 December 2026

This update is based on MandiMind-Daily. No training, database migration, new credentials or dependency changes are needed. Keep the original virtual environment and scheduled task when installing in the same folder. With the app stopped, back up the existing project, excluding .venv and node_modules, and expand the update ZIP into the project root. The update includes no market data, credentials or scheduled task files. Reports represent the bundled daily snapshot and can be regenerated below.

## What changed

- Forecast and risk resolve legacy aliases against the 112 active catalog entries, instead of testing all 128 metadata files as distinct markets. The selected model supplies the reliability score. Best-model fields remain available for comparison. The 56 differences previously found are legitimate differences in model selection and historical rank. The new test requires the evaluated model to match the deployed model.
- 75 Naive forecasts are labeled BASELINE_ONLY. Among 37 XGBoost series, 15 were GOOD, 6 MODERATE and 16 POOR compared with Naive on historical holdout MAE. This is historical relative accuracy, not a probability. Unknown inputs no longer silently score as low. The English and Kannada results panel includes the model and last observation.
- Price risk uses the latest 60 actual observations and existing trend rules. Full historical volatility remains in the agent response. Overall risk is the highest component. Eligibility and freshness rules are unchanged. A historical price is not a live quote.
- All 128 portable UBJ copies matched the original loaded regressors exactly on 128 deterministic inputs per model, including zero and missing values. The original trusted joblib files are retained. A changed source hash triggers fallback to the new local model until the portable copy is regenerated. Only run training.export_portable on trusted project models. The migration may emit the original pickle warning. Regular predictions used native models without this warning. No training changes.
- Snapshot results in agents/price_forecasting/results include series_review.csv, calendar_review.csv, risk_backtest.csv and test reports under multi_series. Review extreme price changes with the source owner for units and grade changes. Never fill missing dates with invented prices.

## Walk-forward comparison

For each active series, start after 20 holdout observations, step forward 14 observations and require at least 90 past observations and seven subsequent prices. Only past holdout errors inform model reliability. Estimate quality as of the cutoff using the available provisional calendar. Compare the rating to the largest absolute proportional change from the cutoff price in the next seven observed prices. Grades 1, 2 and 3 correspond to below 5%, 5% to below 10%, and at least 10%. These are exploratory price-movement proxies. They do not measure loss or profit. Gaps can stretch seven observations beyond seven calendar days. This is a model-selection study on historical data, not a fresh independent test or an evaluation of seven-step forecast accuracy. More frequently observed series contribute more cases.

Each row covers 1,429 cutoffs across 112 series, including 1,112 high-movement events.

| Window | Policy | Mean absolute grade error | Missed high events |
|---|---|---:|---:|
| Full | Maximum | .3114 | 116 |
| 30 | Maximum | .3128 | 149 |
| 60 | Maximum | .2967 | 116 |
| 90 | Maximum | .2995 | 111 |
| Full | Weighted | .3611 | 261 |
| 30 | Weighted | .4703 | 429 |
| 60 | Weighted | .4542 | 412 |
| 90 | Weighted | .4563 | 412 |

The 60-observation maximum minimized average error. The 90-observation maximum missed five fewer high events. Monitor both on new data. The experimental score weights price, model and data 40/35/25 with cutoffs 1.5 and 2.5 and high overrides for severe volatility, poor data or poor model performance. It is only used in the backtest.

## Snapshot and verification

The master contained 120,742 clean observations through 13 December. All 112 forecasting, risk and combined tests passed, including model identity. All 784 forecast rows were unchanged. 16 actionable, 96 stale. 99 high, 13 medium, zero low. Maize at Haveri, Harihara, Dharwad and Shivamogga moved to high. Maize at Bhadravathi, onion at Gauribidanur and cotton at Annigeri and Nargund moved to medium. Five actionable medium cases include maize at Ron, Laxmeshwar, Ranebennur and Mundargi and Bengal Gram at Gadag. Eligibility for a final sale also depends on routing and trading rules.

Calendar smoke checks passed across 51 active markets. Of 74 provisional schedules, 53 disagree with enabled weekdays and six lack listings. Daily means all seven days. The existing calendar uses listed trading days when available. Ask the data owner to verify before editing. No coordinates, calendars, account settings or live services changed.

25 backend tests passed and the frontend built with a bundle size warning. Linux tests used Python 3.12 and XGBoost 3.4.1. Batch tests reused immutable file reads within the test process. Windows execution, live ingestion and external services remain unverified.

## Run from the project root in PowerShell

~~~powershell
$py = ".\.venv\Scripts\python.exe"
& $py -m unittest discover -s backend -t .
& $py -m agents.price_forecasting.training.test_calendar_integration
& $py -m agents.price_forecasting.training.test_forecasting_interface
& $py -m agents.price_forecasting.training.test_risk_assessment_batch
& $py -m agents.price_forecasting.training.test_combined_agent_interface
& $py -m agents.price_forecasting.training.review_inputs
& $py -m agents.price_forecasting.training.backtest_risk
Push-Location frontend
npm.cmd run build
Pop-Location
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\run_app.ps1
~~~

Run review_inputs after the interface tests to refresh the two review lists. The daily price task does not regenerate these reports.
