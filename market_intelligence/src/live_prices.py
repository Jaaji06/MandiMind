import os
import requests
import pandas as pd
from dotenv import load_dotenv

try:
    from check_mandi_days import (
        clean_district,
        clean_market_name,
        UNIFIED_MARKET_MAP,
        CHIKKABALLAPUR_MARKETS,
    )
except ImportError:
    from market_intelligence.src.check_mandi_days import (
        clean_district,
        clean_market_name,
        UNIFIED_MARKET_MAP,
        CHIKKABALLAPUR_MARKETS,
    )

# 1. Load your secret API key from the .env file
load_dotenv()
API_KEY = os.getenv("DATA_GOV_API_KEY")

RESOURCE_ID = "9ef84268-d588-465a-a308-a864a43d0070"
API_URL = f"https://api.data.gov.in/resource/{RESOURCE_ID}"

# Automatically find your combined_mandi_master.csv file
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MASTER_CSV = os.path.join(BASE_DIR, "data", "combined_mandi_master.csv")


def get_current_prices(crop_name: str, hist_df: pd.DataFrame = None) -> pd.DataFrame:
    """
    Fetches live today prices for ONE crop from data.gov.in with unified APMC names.
    Falls back to combined_mandi_master.csv if the website has no data today.
    """
    if hist_df is None:
        hist_df = pd.read_csv(MASTER_CSV)

    params = {
        "api-key": API_KEY,
        "format": "json",
        "limit": 500,
        "filters[state]": "Karnataka",
        "filters[commodity]": crop_name.strip(),
    }

    try:
        response = requests.get(API_URL, params=params, timeout=8)
        response.raise_for_status()
        records = response.json().get("records", [])

        if len(records) > 0:
            live_df = pd.DataFrame(records).rename(columns={
                "commodity": "Commodity",
                "district": "District",
                "market": "Market",
                "arrival_date": "Arrival_Date",
                "min_price": "Min_Price",
                "max_price": "Max_Price",
                "modal_price": "Modal_Price",
            })

            # Standardize Commodity, District, and Market names to match master & calendar CSVs
            live_df["Commodity"] = live_df["Commodity"].astype(str).str.strip().str.title()
            live_df["District"] = live_df["District"].apply(clean_district)
            live_df["Market"] = live_df["Market"].apply(clean_market_name)
            live_df.loc[live_df["Market"].isin(CHIKKABALLAPUR_MARKETS), "District"] = "Chikkaballapur"
            live_df["Market"] = live_df.apply(
                lambda r: UNIFIED_MARKET_MAP.get((r["District"], r["Market"]), r["Market"]),
                axis=1,
            )

            for col in ["Min_Price", "Max_Price", "Modal_Price"]:
                live_df[col] = pd.to_numeric(live_df[col], errors="coerce")
                live_df.loc[live_df[col] <= 0, col] = None

            live_df = live_df.dropna(subset=["Modal_Price"])
            live_df["Min_Price"] = live_df["Min_Price"].fillna(live_df["Modal_Price"])
            live_df["Max_Price"] = live_df["Max_Price"].fillna(live_df["Modal_Price"])

            if not live_df.empty:
                clean_live = (
                    live_df.groupby(["Commodity", "District", "Market", "Arrival_Date"], as_index=False)
                    .agg({
                        "Min_Price": "min",
                        "Max_Price": "max",
                        "Modal_Price": "median",
                    })
                )
                clean_live["Data_Source"] = "LIVE_API"
                return clean_live

    except Exception:
        pass  # Silently switch to backup CSV if API fails or times out

    # BACKUP PLAN: Grab the latest auction row per (District, Market) from combined_mandi_master.csv
    crop_df = hist_df[hist_df["Commodity"].str.lower() == crop_name.strip().lower()].copy()
    crop_df = crop_df.sort_values("Arrival_Date")

    latest_backup = crop_df.groupby(["District", "Market"], as_index=False).tail(1).copy()
    latest_backup["Data_Source"] = "HISTORICAL_FALLBACK"
    return latest_backup


def get_all_crops_current_prices() -> pd.DataFrame:
    """
    Automatically reads EVERY crop in combined_mandi_master.csv
    and fetches today's price (or latest backup) for all of them!
    """
    hist_df = pd.read_csv(MASTER_CSV)
    all_crops = sorted(hist_df["Commodity"].dropna().unique())
    print(f"Found {len(all_crops)} crops in your master CSV: {all_crops}\n")

    all_results = []
    for crop in all_crops:
        crop_prices = get_current_prices(crop, hist_df=hist_df)
        source = crop_prices["Data_Source"].iloc[0] if not crop_prices.empty else "NO_DATA"
        print(f"-> {crop}: {len(crop_prices)} mandis loaded ({source})")
        all_results.append(crop_prices)

    return pd.concat(all_results, ignore_index=True)


def update_master_csv_with_live(new_prices_df: pd.DataFrame):
    """
    Appends any newly fetched LIVE_API rows into combined_mandi_master.csv
    and removes duplicates so your main CSV stays up to date.
    """
    live_only = new_prices_df[new_prices_df["Data_Source"] == "LIVE_API"].copy()
    if live_only.empty:
        print("No new LIVE_API rows today — master CSV left unchanged.")
        return

    hist_df = pd.read_csv(MASTER_CSV)
    hist_df["Arrival_Date"] = pd.to_datetime(hist_df["Arrival_Date"]).dt.strftime("%Y-%m-%d")

    live_only["Arrival_Date"] = pd.to_datetime(
        live_only["Arrival_Date"], dayfirst=True, errors="coerce"
    ).dt.strftime("%Y-%m-%d")
    live_only = live_only.dropna(subset=["Arrival_Date"])

    cols = ["Commodity", "District", "Market", "Arrival_Date", "Min_Price", "Max_Price", "Modal_Price"]
    combined = pd.concat([hist_df[cols], live_only[cols]], ignore_index=True)

    # Keep the newest row if the same (Crop, District, Market, Date) already exists
    combined = combined.drop_duplicates(
        subset=["Commodity", "District", "Market", "Arrival_Date"], keep="last"
    )
    combined = combined.sort_values(["Commodity", "District", "Market", "Arrival_Date"]).reset_index(drop=True)
    combined.to_csv(MASTER_CSV, index=False)
    print(f"Updated {MASTER_CSV} with {len(live_only)} new live price records!")


# --- TEST ALL CROPS AT ONCE ---
if __name__ == "__main__":
    everything = get_all_crops_current_prices()
    print("\nPreview of all crops combined:")
    print(everything[["Commodity", "District", "Market", "Arrival_Date", "Modal_Price", "Data_Source"]].head(20))
    update_master_csv_with_live(everything)