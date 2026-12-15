# MandiMind Phase 6 • 14 December 2026

Use the cumulative ZIP over MandiMind-Daily or the Phase 6 patch over an installation that has the Combined and Phase 5 updates. Stop the app and back up local edits before expanding into the root containing run_app.ps1. Neither package includes the master CSV or .env files. The patch needs no new dependencies. Frontend changes include the Kannada and daily CSV displays.

## How to read the results

In a real analysis, open Price forecast and select a mandi. Each eligible price may have a range in rupees per quintal. The recommended future date also has a range on the main results card when available. A 90% target is per date, not simultaneous coverage for all seven dates. The percentage printed alongside it is measured on later historical test dates. Ranges are exploratory. They do not alter selling eligibility, risk, route, storage, profit or ranking. Historical coverage below the target is flagged. No guarantee applies to future prices or returns.

## Method and limits

For each catalog series use its selected model. Simulate up to 210 historical origins from the development cutoff onward. Use Naive or refit XGBoost every 30 observations on earlier data. The fitted historical models approximate the current model. Generate nine recursive calendar steps, including up to two bridge sessions. Keep actual exact-date matches only, at most once per target date within each series and horizon. Use the first 70% of origins to define a date boundary. Calibration targets must precede that boundary and test origins start at or after it. For each horizon use the ceil(0.9 × (n+1)) ranked absolute calibration error as a symmetric radius with a zero price floor. Require 30 calibration matches and 10 later test matches. Suppress missing, zero-width, stale, non-actionable or model-mismatched ranges. Suppress ranges if the latest observation predates the calibration snapshot or advances more than 30 days beyond it.

676 of 1,008 series/step combinations had enough data. Across these combinations, 18,652 of 23,437 test predictions were inside their ranges (79.6%). These predictions overlap across steps and are not independent. The provisional calendar, sparse reporting, serial dependence and changing markets limit interpretation. This is a historical evaluation using the supplied snapshot. Do not present the target as achieved accuracy.

At the snapshot date 104 of 112 displayed steps across 16 actionable series had ranges. The other 96 stale series had none. See availability.csv and agents/price_forecasting/results/multi_series/price_intervals.csv. The calibration file is separate from the scheduled price refresh. Rebuild after model, calendar or material data changes. Back up local calibration results first.

## Optional refresh from project root in PowerShell

    .\\.venv\\Scripts\\python.exe member2_review\\phase6\\calibrate.py
    .\\.venv\\Scripts\\python.exe member2_review\\phase6\\verify.py
    .\\.venv\\Scripts\\python.exe -m unittest discover -s backend -t .

The verifier compares the two modes with identical price inputs. The packaged regression test for Ranebennur refers to the supplied December snapshot.
