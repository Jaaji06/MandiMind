# Market Intelligence Module (Member 1)

## 1. Setup
Install required libraries:
pip install pandas requests python-dotenv

## 2. How to Run
From Python, call:
from market_intelligence.src.agent import run_market_intelligence
result = run_market_intelligence(crop="Tomato", farmer_location="Ramanagara")

## 3. What It Returns (Output Keys)
- `farmer_origin`: Starting district entered by the farmer
- `crop`: Selected crop name
- `eligible_mandis_count`: Number of nearby active markets found
- `mandis`: List of active APMC markets, each containing:
  - `mandi_name` (APMC market yard name)
  - `district` (Parent district name)
  - `current_modal_price`, `min_price`, `max_price`
  - `price_trend_pct` (% change vs last 7 records)
  - `data_source` (`LIVE_API` or `HISTORICAL_FALLBACK`)
  - `historical_prices` (List of past `date` and `modal_price` values for forecasting)

## 4. Notes
- If a farmer's local district has no records for a crop (e.g., Maize in Ramanagara), `farmer_origin` stays as their starting location and nearby active hubs are returned.
- The `Arrivals` column was not included in the downloaded government CSVs.