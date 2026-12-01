import os
import re
import time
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


def _norm_crop(name: str) -> str:
    """Normalizes crop names so spacing differences like 'Arecanut(' vs 'Arecanut (' still match."""
    return re.sub(r"\s+", "", str(name).strip().lower())


def _fetch_karnataka_records(commodity: str = None) -> list:
    if not API_KEY:
        print("[API Warning]: DATA_GOV_API_KEY is missing in .env")
        return []

    all_records = []
    offset = 0
    limit = 500

    while True:
        params = {
            "api-key": API_KEY,
            "format": "json",
            "limit": limit,
            "offset": offset,
            "filters[state]": "Karnataka",
        }
        if commodity:
            params["filters[commodity]"] = commodity.strip()

        page_records = None
        total = 0
        for attempt in range(2):
            try:
                response = requests.get(API_URL, params=params, timeout=(10, 25))
                response.raise_for_status()
                payload = response.json()
                page_records = payload.get("records", [])
                total = int(payload.get("total", len(page_records)))
                break
            except Exception as e:
                if attempt == 0:
                    time.sleep(1.5)
                else:
                    print(f"[API Warning]: {e}")

        if not page_records:
            break

        all_records.extend(page_records)
        offset += len(page_records)
        if offset >= total:
            break

    return all_records
    """
    Fetches live Karnataka records from data.gov.in with generous timeout and 1 retry
    so slow government server responses do not fail at 10s.
    """
    if not API_KEY:
        print("[API Warning]: DATA_GOV_API_KEY is missing in .env")
        return []

    params = {
        "api-key": API_KEY,
        "format": "json",
        "limit": 500,
        "filters[state]": "Karnataka",
    }
    if commodity:
        params["filters[commodity]"] = commodity.strip()

    for attempt in range(2):
        try:
            # (connect_timeout=10s, read_timeout=25s)
            response = requests.get(API_URL, params=params, timeout=(10, 25))
            response.raise_for_status()
            return response.json().get("records", [])
        except Exception as e:
            if attempt == 0:
                time.sleep(1.5)
            else:
                print(f"[API Warning]: {e}")
    return []


def _parse_records_for_crop(records: list, crop_name: str) -> pd.DataFrame:
    """Filters and standardizes raw API records for a single crop."""
    if not records:
        return pd.DataFrame()

    live_df = pd.DataFrame(records).rename(columns={
        "commodity": "Commodity",
        "district": "District",
        "market": "Market",
        "arrival_date": "Arrival_Date",
        "min_price": "Min_Price",
        "max_price": "Max_Price",
        "modal_price": "Modal_Price",
    })

    target_norm = _norm_crop(crop_name)
    live_df = live_df[live_df["Commodity"].apply(_norm_crop) == target_norm].copy()
    if live_df.empty:
        return pd.DataFrame()

    live_df["Commodity"] = crop_name.strip()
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

    if live_df.empty:
        return pd.DataFrame()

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


def get_current_prices(
    crop_name: str, hist_df: pd.DataFrame = None, prefetched_records: list = None
) -> pd.DataFrame:
    """
    Fetches live today prices for ONE crop from data.gov.in with unified APMC names.
    Reuses prefetched_records when available; falls back to combined_mandi_master.csv if empty.
    """
    if hist_df is None:
        hist_df = pd.read_csv(MASTER_CSV)

    records = (
        prefetched_records
        if prefetched_records is not None
        else _fetch_karnataka_records()
    )
    clean_live = _parse_records_for_crop(records, crop_name)
    if not clean_live.empty:
        return clean_live

    # BACKUP PLAN: Grab the latest auction row per (District, Market) from combined_mandi_master.csv
    crop_df = hist_df[hist_df["Commodity"].str.lower() == crop_name.strip().lower()].copy()
    crop_df = crop_df.sort_values("Arrival_Date")

    latest_backup = crop_df.groupby(["District", "Market"], as_index=False).tail(1).copy()
    latest_backup["Data_Source"] = "HISTORICAL_FALLBACK"
    return latest_backup


def get_all_crops_current_prices() -> pd.DataFrame:
    """
    Fetches Karnataka live prices ONCE and maps them across EVERY crop in combined_mandi_master.csv.
    """
    hist_df = pd.read_csv(MASTER_CSV)
    all_crops = sorted(hist_df["Commodity"].dropna().unique())
    print(f"Found {len(all_crops)} crops in your master CSV: {all_crops}\n")

    print("Fetching live Karnataka batch from data.gov.in (single fast call)...")
    shared_records = _fetch_karnataka_records()
    print(f"Received {len(shared_records)} total live Karnataka rows from API.\n")

    all_results = []
    for crop in all_crops:
        crop_prices = get_current_prices(
            crop, hist_df=hist_df, prefetched_records=shared_records
        )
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