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

load_dotenv()
API_KEY = os.getenv("DATA_GOV_API_KEY")

RENDER_PRICES_URL = "https://mandi-api.onrender.com/v1/prices"
RESOURCE_ID = "9ef84268-d588-465a-a308-a864a43d0070"
GOVT_API_URL = f"https://api.data.gov.in/resource/{RESOURCE_ID}"

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MASTER_CSV = os.path.join(BASE_DIR, "data", "combined_mandi_master.csv")


def _norm_crop(name: str) -> str:
    """Normalizes crop names so spacing differences like 'Arecanut(' vs 'Arecanut (' still match."""
    return re.sub(r"\s+", "", str(name).strip().lower())


def _standardize_and_aggregate(records: list, crop_name: str, source_label: str) -> pd.DataFrame:
    """Standardizes raw mandi-level API records to match unified APMC district/market names."""
    if not records:
        return pd.DataFrame()

    raw_df = pd.DataFrame(records)
    col_map = {}
    for c in raw_df.columns:
        cl = c.lower().strip()
        if cl in ("commodity", "crop"):
            col_map[c] = "Commodity"
        elif cl in ("district", "district_name"):
            col_map[c] = "District"
        elif cl in ("market", "market_name", "mandi"):
            col_map[c] = "Market"
        elif cl in ("arrival_date", "date", "price_date"):
            col_map[c] = "Arrival_Date"
        elif cl in ("min_price", "min"):
            col_map[c] = "Min_Price"
        elif cl in ("max_price", "max"):
            col_map[c] = "Max_Price"
        elif cl in ("modal_price", "modal", "price"):
            col_map[c] = "Modal_Price"

    live_df = raw_df.rename(columns=col_map)
    required = {"Commodity", "District", "Market", "Arrival_Date", "Modal_Price"}
    if not required.issubset(set(live_df.columns)):
        return pd.DataFrame()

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
        if col not in live_df.columns:
            live_df[col] = None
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
    clean_live["Data_Source"] = source_label
    return clean_live


def _fetch_render_records(crop_name: str = None) -> list:
    """Tier 1: Fetches mandi-level Karnataka prices directly from keyless Render API."""
    params = {"state": "Karnataka", "limit": 1000}
    if crop_name:
        params["commodity"] = crop_name.strip()

    for attempt in range(2):
        try:
            response = requests.get(RENDER_PRICES_URL, params=params, timeout=(10, 40))
            response.raise_for_status()
            payload = response.json()
            if isinstance(payload, list):
                return payload
            if isinstance(payload, dict):
                return payload.get("data") or payload.get("records") or payload.get("prices") or []
        except Exception as e:
            if attempt == 0:
                time.sleep(2.5)
            else:
                print(f"[Tier 1 Render API Warning]: {e}")
    return []


def _fetch_govt_records(commodity: str = None) -> list:
    """Tier 2: Fetches paginated Karnataka records from data.gov.in using DATA_GOV_API_KEY."""
    if not API_KEY:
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
                response = requests.get(GOVT_API_URL, params=params, timeout=(10, 20))
                response.raise_for_status()
                payload = response.json()
                page_records = payload.get("records", [])
                total = int(payload.get("total", len(page_records)))
                break
            except Exception as e:
                if attempt == 0:
                    time.sleep(1.5)
                else:
                    print(f"[Tier 2 Govt API Warning]: {e}")

        if not page_records:
            break

        all_records.extend(page_records)
        offset += len(page_records)
        if offset >= total:
            break

    return all_records


def get_current_prices(
    crop_name: str,
    hist_df: pd.DataFrame = None,
    prefetched_render: list = None,
    prefetched_govt: list = None,
) -> pd.DataFrame:
    """
    1. Tries keyless mandi-api.onrender.com/v1/prices FIRST (LIVE_API)
    2. Tries data.gov.in SECOND using DATA_GOV_API_KEY (GOVT_BACKUP_API)
    3. Falls back to combined_mandi_master.csv THIRD (HISTORICAL_FALLBACK)
    """
    if hist_df is None:
        hist_df = pd.read_csv(MASTER_CSV)

    # Tier 1: Keyless Render API (Primary)
    render_records = (
        prefetched_render if prefetched_render is not None else _fetch_render_records()
    )
    clean_render = _standardize_and_aggregate(render_records, crop_name, "LIVE_API")
    if not clean_render.empty:
        return clean_render

    # Tier 2: Govt data.gov.in API (Secondary)
    govt_records = (
        prefetched_govt if prefetched_govt is not None else _fetch_govt_records()
    )
    clean_govt = _standardize_and_aggregate(govt_records, crop_name, "GOVT_BACKUP_API")
    if not clean_govt.empty:
        return clean_govt

    # Tier 3: Offline CSV Fallback (Tertiary)
    crop_df = hist_df[hist_df["Commodity"].str.lower() == crop_name.strip().lower()].copy()
    crop_df = crop_df.sort_values("Arrival_Date")

    latest_backup = crop_df.groupby(["District", "Market"], as_index=False).tail(1).copy()
    latest_backup["Data_Source"] = "HISTORICAL_FALLBACK"
    return latest_backup


def get_all_crops_current_prices() -> pd.DataFrame:
    """Fetches current prices across all crops using Render first, Govt API second, CSV third."""
    hist_df = pd.read_csv(MASTER_CSV)
    all_crops = sorted(hist_df["Commodity"].dropna().unique())
    print(f"Found {len(all_crops)} crops in your master CSV: {all_crops}\n")

    print("1. Fetching Karnataka batch from keyless Render API (Primary)...")
    render_records = _fetch_render_records()
    print(f"   Received {len(render_records)} Karnataka rows from Render API.")

    # Only call the Govt API if Render returned 0 rows OR missed any of your crops
    render_crops = {_norm_crop(r.get("commodity") or r.get("crop") or "") for r in render_records}
    missing_crops = [c for c in all_crops if _norm_crop(c) not in render_crops]

    govt_records = []
    if missing_crops and API_KEY:
        print(f"2. Checking Govt data.gov.in API (Secondary) for {len(missing_crops)} remaining crop(s)...")
        govt_records = _fetch_govt_records()
        print(f"   Received {len(govt_records)} Karnataka rows from Govt API.\n")
    else:
        print("2. Skipping Govt API (Render covered all crops or no key set).\n")

    all_results = []
    for crop in all_crops:
        crop_prices = get_current_prices(
            crop,
            hist_df=hist_df,
            prefetched_render=render_records,
            prefetched_govt=govt_records,
        )
        source = crop_prices["Data_Source"].iloc[0] if not crop_prices.empty else "NO_DATA"
        print(f"-> {crop}: {len(crop_prices)} mandis loaded ({source})")
        all_results.append(crop_prices)

    return pd.concat(all_results, ignore_index=True)


def update_master_csv_with_live(new_prices_df: pd.DataFrame):
    """Appends newly fetched online rows (Render or Govt API) into combined_mandi_master.csv."""
    live_only = new_prices_df[
        new_prices_df["Data_Source"].isin(["LIVE_API", "GOVT_BACKUP_API"])
    ].copy()
    if live_only.empty:
        print("No new online rows today — master CSV left unchanged.")
        return

    hist_df = pd.read_csv(MASTER_CSV)
    hist_df["Arrival_Date"] = pd.to_datetime(
        hist_df["Arrival_Date"], format="mixed", dayfirst=True, errors="coerce"
    ).dt.strftime("%Y-%m-%d")

    live_only["Arrival_Date"] = pd.to_datetime(
        live_only["Arrival_Date"], format="mixed", dayfirst=True, errors="coerce"
    ).dt.strftime("%Y-%m-%d")
    live_only = live_only.dropna(subset=["Arrival_Date"])

    cols = ["Commodity", "District", "Market", "Arrival_Date", "Min_Price", "Max_Price", "Modal_Price"]
    combined = pd.concat([hist_df[cols], live_only[cols]], ignore_index=True)

    combined = combined.drop_duplicates(
        subset=["Commodity", "District", "Market", "Arrival_Date"], keep="last"
    )
    combined = combined.sort_values(["Commodity", "District", "Market", "Arrival_Date"]).reset_index(drop=True)
    combined.to_csv(MASTER_CSV, index=False)
    print(f"Updated {MASTER_CSV} with {len(live_only)} new online price records!")


if __name__ == "__main__":
    everything = get_all_crops_current_prices()
    print("\nPreview of all crops combined:")
    print(everything[["Commodity", "District", "Market", "Arrival_Date", "Modal_Price", "Data_Source"]].head(20))
    update_master_csv_with_live(everything)