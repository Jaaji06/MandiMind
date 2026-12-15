# Price Forecasting and Risk Assessment Module (Member 2)

## 1. Overview

This module contains the Price Forecasting Agent and Risk Assessment Agent for MandiMind.

The agents use historical crop-market price data to generate price forecasts, assess market and data risks, and provide decision-support information for farmers.

## 2. Main Components

### Price Forecasting Agent
- Generates multi-step price forecasts for supported crop-market combinations.
- Uses the selected model for each series, including XGBoost or a Naive baseline.
- Produces forecast dates, predicted prices, model information, and data freshness details.
- Applies freshness and actionability checks to avoid presenting outdated forecasts as current selling advice.

### Risk Assessment Agent
- Evaluates historical price volatility and price trends.
- Assesses data reliability using observation gaps, repeated prices, and unusual price changes.
- Evaluates historical model performance against the Naive baseline.
- Produces price risk, data risk, forecast reliability, overall risk, and warning flags.

## 3. Data and Model Artifacts

The agents use the combined mandi dataset:

`market_intelligence/data/combined_mandi_master.csv`

Multi-series model artifacts and metadata are stored under:

`agents/price_forecasting/models/multi_series/`

The active crop-market series are listed in:

`agents/price_forecasting/results/multi_series/multi_series_model_summary.csv`

## 4. Testing

Run the forecasting interface test from the project root:

```powershell
python .\agents\price_forecasting\training\test_forecasting_interface.py
```

Run the risk assessment batch test:

```powershell
python .\agents\price_forecasting\training\test_risk_assessment_batch.py
```

## 5. Validation Results

- Forecasting interface: 33 active crop-market series passed.
- Risk assessment interface: 49 tested series passed.
- Model metadata validation: 49 artifacts passed validation.

The risk batch includes legacy metadata in addition to the active series.

## 6. Important Limitations

- Forecasts depend on the availability and freshness of mandi price observations.
- The latest observations are stale for the currently tested active series, so the forecasting agent marks them non-actionable for current selling decisions.
- Historical holdout performance does not guarantee future forecast accuracy.
- Mandi operating calendars are provisional; session-based freshness and gap calculations are estimates.
- The agents provide decision support and do not guarantee future prices or profits.
