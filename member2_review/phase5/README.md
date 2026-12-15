# Coverage review • 14 December 2026

Install over the Combined Update. The package includes the Phase 3 and 4 experiments. The only runtime change is in forecast_calendar_adapter.py. It uses a unique exact schedule name when the original mapping lacks an entry. The coverage audit also checks district and mandi identity. It never changes operating days or coordinates.

From the MandiMind project root in PowerShell, refresh the review after real price updates.

    .\.venv\Scripts\python.exe member2_review\phase5\coverage.py

Use --as-of 2026-12-14 to repeat the date cutoff on the same dataset. For optional offline training append --stage. It creates a new candidate folder only when an undeployed series has at least 300 unique observation days spanning at least 365 days, a matching schedule, age at most 14 days and at most two missed sessions. No candidate is promoted. Check holdout performance, identity, coordinates, calendar and costs before any release. New data does not automatically deploy models.

coverage.csv lists every uncovered pair. Fresh checks date and missed sessions only. A missing calendar prevents this check. Days_short and Span_short are independent. The review covers data quality, not route eligibility.

baseline_tests.csv compares the last value to a seven-observation median for series with at least 60 observations across a year. It checks up to eight weekly observation blocks on configured future selling dates with actual observations. Different cutoffs may target the same day. Small samples do not justify production forecasts. These results are separate from the training gate.

The original 112 pairs passed calendar integration checks. The isolated training path was tested on a copy of Maize at Ranebennur. None of the 152 missing pairs qualified for training.
