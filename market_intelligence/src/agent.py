import os
import json
import pandas as pd
try:
    from live_prices import get_current_prices
except ImportError:
    from market_intelligence.src.live_prices import get_current_prices
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MASTER_CSV = os.path.join(BASE_DIR, "data", "combined_mandi_master.csv")

# Surrounding districts (~100-150 km radius) for each starting location
SURROUNDING_DISTRICTS = {
    "Ramanagara": ["Ramanagara", "Bengaluru", "Kolar", "Chikkaballapur", "Mysuru"],
    "Bengaluru": ["Bengaluru", "Ramanagara", "Kolar", "Chikkaballapur", "Mysuru"],
    "Kolar": ["Kolar", "Chikkaballapur", "Bengaluru", "Ramanagara"],
    "Chikkaballapur": ["Chikkaballapur", "Kolar", "Bengaluru", "Ramanagara"],
    "Mysuru": ["Mysuru", "Ramanagara", "Bengaluru", "Chitradurga"],
    "Davanagere": ["Davanagere", "Haveri", "Chitradurga", "Shivamogga"],
    "Haveri": ["Haveri", "Davanagere", "Shivamogga", "Hubballi", "Gadag"],
    "Chitradurga": ["Chitradurga", "Davanagere", "Shivamogga", "Bengaluru"],
    "Shivamogga": ["Shivamogga", "Davanagere", "Haveri", "Chitradurga"],
    "Hubballi": ["Hubballi", "Gadag", "Belagavi", "Haveri"],
    "Belagavi": ["Belagavi", "Hubballi", "Gadag"],
    "Gadag": ["Gadag", "Hubballi", "Haveri", "Belagavi"],
    "Vijayapura": ["Vijayapura", "Belagavi", "Gadag", "Hubballi"]
}

# Nearest active districts if a crop is not traded locally (e.g., Maize in Ramanagara)
CROP_BACKUP_DISTRICTS = {
    "Maize": ["Mysuru", "Chitradurga", "Davanagere", "Haveri"]
}


def run_market_intelligence(crop: str, farmer_location: str) -> dict:
    """
    Finds nearest active districts for the crop and returns individual
    APMC market names from the 'Market' column.
    """
    crop_clean = crop.strip().title()
    location_clean = farmer_location.strip().title()

    hist_df = pd.read_csv(MASTER_CSV)
    crop_hist = hist_df[hist_df["Commodity"].str.lower() == crop_clean.lower()].copy()

    if crop_hist.empty:
        return {"error": f"No historical records found for crop: {crop_clean}"}

    # 1. Find surrounding districts that have active markets (>= 10 records)
    nearby_districts = SURROUNDING_DISTRICTS.get(location_clean, [location_clean])
    eligible_df = crop_hist[crop_hist["District"].isin(nearby_districts)]

    # If local belt has no records (e.g., Ramanagara for Maize), route to nearest active districts
    if eligible_df.empty:
        backup_districts = CROP_BACKUP_DISTRICTS.get(
            crop_clean, crop_hist["District"].unique().tolist()
        )
        eligible_df = crop_hist[crop_hist["District"].isin(backup_districts)]

    # Keep individual Markets from the 'Market' column with at least 10 auction records
    market_counts = eligible_df.groupby(["District", "Market"]).size()
    active_markets = market_counts[market_counts >= 10].index.tolist()

    # 2. Fetch latest prices (LIVE_API with HISTORICAL_FALLBACK)
    current_df = get_current_prices(crop_clean, hist_df=hist_df)

    mandi_results = []
    for district, market_name in active_markets:
        m_hist = eligible_df[
            (eligible_df["District"] == district) & (eligible_df["Market"] == market_name)
        ].sort_values("Arrival_Date")

        # Match live price by Market first, then fall back to District or latest history
        m_curr = current_df[
            (current_df["District"] == district)
            & (current_df["Market"].str.contains(market_name, case=False, na=False))
        ]
        if m_curr.empty:
            m_curr = current_df[current_df["District"] == district]

        if not m_curr.empty:
            curr_row = m_curr.iloc[-1]
            modal_price = float(curr_row["Modal_Price"])
            min_price = float(curr_row["Min_Price"])
            max_price = float(curr_row["Max_Price"])
            latest_date = str(curr_row["Arrival_Date"])
            data_source = str(curr_row["Data_Source"])
        else:
            last_row = m_hist.iloc[-1]
            modal_price = float(last_row["Modal_Price"])
            min_price = float(last_row["Min_Price"])
            max_price = float(last_row["Max_Price"])
            latest_date = str(last_row["Arrival_Date"])
            data_source = "HISTORICAL_FALLBACK"

        # Recent price trend % over the last 7 auction records
        recent_7 = m_hist.tail(7)["Modal_Price"]
        prev_avg = float(recent_7.mean()) if not recent_7.empty else modal_price
        trend_pct = round(((modal_price - prev_avg) / prev_avg) * 100, 2) if prev_avg > 0 else 0.0

        history_series = [
            {"date": str(r["Arrival_Date"]), "modal_price": float(r["Modal_Price"])}
            for _, r in m_hist.iterrows()
        ]

        mandi_results.append({
            "mandi_name": market_name,      # Actual name from the Market column
            "district": district,           # Parent district for Member 3's distance lookup
            "latest_date": latest_date,
            "current_modal_price": modal_price,
            "min_price": min_price,
            "max_price": max_price,
            "price_trend_pct": trend_pct,
            "data_source": data_source,
            "historical_prices": history_series
        })

    mandi_results.sort(key=lambda x: x["current_modal_price"], reverse=True)

    return {
        "farmer_origin": location_clean,
        "crop": crop_clean,
        "eligible_mandis_count": len(mandi_results),
        "mandis": mandi_results
    }
if __name__ == "__main__":
    # Test Case 1: Tomato from Ramanagara
    test_1 = run_market_intelligence("Tomato", "Ramanagara")
    print("=== TEST 1: Tomato from Ramanagara ===")
    for m in test_1["mandis"]:
        print(f"{m['mandi_name']} ({m['district']}): ₹{m['current_modal_price']}/q | Trend: {m['price_trend_pct']}% | Source: {m['data_source']}")

    # Test Case 2: Maize from Davanagere
    test_2 = run_market_intelligence("Maize", "Davanagere")
    print("\n=== TEST 2: Maize from Davanagere ===")
    for m in test_2["mandis"]:
        print(f"{m['mandi_name']} ({m['district']}): ₹{m['current_modal_price']}/q | Trend: {m['price_trend_pct']}% | Source: {m['data_source']}")

    # Save 2 sample JSON files for Member 2, Member 3, and Member 4
    samples_dir = os.path.join(BASE_DIR, "samples")
    os.makedirs(samples_dir, exist_ok=True)
    with open(os.path.join(samples_dir, "sample_tomato_ramanagara.json"), "w") as f:
        json.dump(test_1, f, indent=2)
    with open(os.path.join(samples_dir, "sample_maize_davanagere.json"), "w") as f:
        json.dump(test_2, f, indent=2)

    print("\nSaved both sample JSON files inside market_intelligence/samples/!")