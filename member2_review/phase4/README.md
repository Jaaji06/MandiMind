# MandiMind • Phase 4 • 14 December 2026

This offline comparison includes Phase 3. Extract into the MandiMind project root after the combined update. No production code, dataset, keys or model files are replaced.

Read selection.csv first. The selected model minimized mean absolute error on earlier dates only. Lower MAE is better. Positive gain means a reduction in later MAE relative to Original. Review means at least 14 validation quotes and 10 test quotes, a practical screen rather than a significance test. Limited means fewer matched quotes. metrics.csv contains MAE, RMSE and MAPE per series and split. forecasts.csv contains the seven forecasts and actual quotes where available. A blank quote means the market did not report a usable price for the estimated date in the snapshot.

## Method

Use the same 16 series selected in the earlier reliability audit. At eight origins spaced seven observations apart, forecast seven estimated open sessions recursively. Evaluate the first five origins for selection and reserve the last three for testing. Exclude validation targets after the first test cutoff. Only compare forecasts with quotes on the same date. Multiple origins may target the same date. The calendar is provisional. The original audit and Phase 3 already examined historical data including these series, so this is exploratory and still needs new data before deployment.

Naive repeats the last price. Original and Expanded are the Phase 3 refits of the existing and expanded XGBoost feature sets. RandomForest and ExtraTrees use 64 trees with the original features. ETS_ANN means additive-error, no-trend, no-seasonality exponential smoothing. ARIMA_110 is an ARIMA(1,1,0) without drift, fitted by conditional least squares. Both statistical models work in observation steps. No statsmodels dependency is needed.

## Reproduce in PowerShell

Run from the MandiMind root with the existing Python virtual environment. For newer data regenerate Phase 3 first. Both scripts use the historical POOR group in agents/price_forecasting/results/series_review.csv. Use the same 16-pair snapshot for these checks.

    .\.venv\Scripts\python.exe member2_review\phase3\experiment.py
    .\.venv\Scripts\python.exe member2_review\phase3\date_check.py
    .\.venv\Scripts\python.exe member2_review\phase4\compare.py

The bundled results are ready to read. Running the commands refreshes experimental CSVs only.
