# Feature experiment, 14 December 2026
Extract into MandiMind after the combined update. No live files are replaced. Results are included. Optional commands from project root follow.

    .\.venv\Scripts\python.exe member2_review\phase3\experiment.py
    .\.venv\Scripts\python.exe member2_review\phase3\date_check.py

Use calendar_comparison.csv first. Entries show mean absolute error per quintal, lower is better. Only 631 of 896 predictions had an actual quote on the forecast date. Missing dates are excluded, and different origins may target the same date. comparison.csv instead pairs forecasts with subsequent observations by position. Only 286 of those pairs aligned by date.

For each of 16 historically poor series, refit at eight origins separated by seven observations. Predict recursively using the provisional calendar and only previous prices. Naive repeats the latest price. Original refits the 13 existing XGBoost features from 14 observations onward. Expanded begins at 30, adding lag, rolling statistics, momentum, seasonality, reporting gap, EMA and last available spread. The different warm-up periods also affect the comparison. Review targets were selected using prior performance, so validate on new dates before deployment. No model changes.
