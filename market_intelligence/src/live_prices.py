from datetime import datetime, timezone, timedelta
import math
from pathlib import Path
import tempfile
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

    raw_df = pd.DataFrame([r for r in records if isinstance(r,dict)
         and str(r.get("state","Karnataka")).strip().casefold()=="karnataka"])
    if raw_df.empty: return pd.DataFrame()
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

    live_df = live_df.dropna(subset=list(required)).copy()
    live_df["Arrival_Date"] = live_df["Arrival_Date"].map(iso_day)
    live_df = live_df[live_df["Arrival_Date"].between("2000-01-01", today())]
    for key in ["District","Market"]:
        live_df=live_df[live_df[key].astype(str).str.strip().ne("")]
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
        live_df.loc[~live_df[col].map(math.isfinite) | (live_df[col] <= 0), col] = None

    live_df = live_df.dropna(subset=["Modal_Price"])
    # Preserve missing bounds rather than inventing them.
    live_df = live_df[~((live_df.Min_Price>live_df.Modal_Price)|(live_df.Max_Price<live_df.Modal_Price))]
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
            response = requests.get(RENDER_PRICES_URL, params=params, headers={"Accept":"application/json","User-Agent":"MandiMind/1.0"}, timeout=(12, 35) if __name__=="__main__" else (5, 12))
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

    deadline=time.monotonic()+45
    for _ in range(10):
        if time.monotonic()>deadline: break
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
                response = requests.get(GOVT_API_URL, params=params, timeout=(4, 10))
                response.raise_for_status()
                payload = response.json()
                page_records = payload.get("records", [])
                total = int(payload.get("total", len(page_records)))
                break
            except Exception as e:
                if attempt == 0:
                    time.sleep(1.5)
                else:
                    print("[Govt backup] request failed")

        if not page_records:
            break

        all_records.extend(page_records)
        offset += len(page_records)
        if offset >= total:
            break

    return all_records


FIELDS = ["Commodity","District","Market","Arrival_Date","Min_Price","Max_Price","Modal_Price"]
KEY = FIELDS[:4]


def today():
    return datetime.now(timezone(timedelta(hours=5,minutes=30))).date().isoformat()


def iso_day(value):
    """Recognize provider ISO and legacy Indian dates without guessing month order."""
    raw=str(value).strip()
    for fmt in ("%Y-%m-%d","%d/%m/%Y","%d-%m-%Y"):
        try:
            return datetime.strptime(raw,fmt).date().isoformat()
        except ValueError:
            continue
    return ""


def online(crop, render, govt):
    frames=[]
    for records,provider in ((render,"Render"),(govt,"Data.gov.in")):
        rows=_standardize_and_aggregate(records,crop,"LIVE_API")
        if not rows.empty:
            rows["Provider"]=provider
            frames.append(rows)
    if not frames:
        return pd.DataFrame(columns=FIELDS+["Data_Source","Provider"])
    return pd.concat(frames,ignore_index=True).drop_duplicates(KEY,keep="first")


def validated_csv(frame, day=None):
    """Filter unusable observations before selecting a market's latest day."""
    day = day or today()
    df = frame.dropna(subset=KEY).copy()
    dates = {d: iso_day(d) for d in df.Arrival_Date.unique()}
    df["Arrival_Date"] = df.Arrival_Date.map(dates)
    price = pd.to_numeric(df.Modal_Price, errors="coerce")
    valid = df.Arrival_Date.between("2000-01-01", day) & price.gt(0) & price.lt(math.inf)
    for col in ("Commodity", "Market", "District"):
        df[col] = df[col].astype(str).str.strip()
        valid &= df[col].ne("")
    for col in ("Min_Price", "Max_Price"):
        if col in df:
            bound = pd.to_numeric(df[col], errors="coerce")
            inside = price.ge(bound) if col == "Min_Price" else price.le(bound)
            valid &= ~df.Arrival_Date.eq(day) | bound.isna() | bound.eq(0) | inside
    df["Modal_Price"] = price
    df = df.loc[valid].sort_values("Arrival_Date").copy()
    # Never choose arbitrarily between conflicting observations for today.
    df = df.loc[~(df.Arrival_Date.eq(day) & df.duplicated(KEY, keep=False))].copy()
    df["Data_Source"] = df.Arrival_Date.eq(day).map({True: "DAILY_CSV", False: "HISTORICAL_FALLBACK"})
    df["Provider"] = "CSV"
    return df


def get_current_prices(crop_name, hist_df=None):
    """Interactive analysis only reads the master. Network access belongs to sync."""
    if hist_df is None:
        hist_df = pd.read_csv(MASTER_CSV)
    hist = hist_df[hist_df.Commodity.map(_norm_crop) == _norm_crop(crop_name)]
    return validated_csv(hist).drop_duplicates(["District", "Market"], keep="last")


def get_all_crops_current_prices():
    """Scheduled ingestion uses all actual observation dates, never backfills from CSV."""
    crops=sorted(pd.read_csv(MASTER_CSV,usecols=["Commodity"]).Commodity.dropna().unique())
    render=_fetch_render_records()
    frames=[online(c,render,[]) for c in crops]
    if API_KEY and any(df.empty for df in frames):
        govt=_fetch_govt_records()
        frames=[online(c,render,govt) for c in crops]
    return pd.concat([x for x in frames if not x.empty],ignore_index=True) if any(not x.empty for x in frames) else pd.DataFrame(columns=FIELDS+["Data_Source"])


def update_master_csv_with_live(new_prices_df):
    """Append missing market days atomically. Preserve original data and date format."""
    path=Path(MASTER_CSV)
    hist=pd.read_csv(path,dtype=str,keep_default_na=False)
    if list(hist)!=FIELDS: raise ValueError("Unexpected master schema")
    known={d:iso_day(d) for d in hist.Arrival_Date.unique()}
    if "" in known.values(): raise ValueError("Unrecognized historical date")
    history=hist.assign(Arrival_Date=hist.Arrival_Date.map(known))
    if history.duplicated(KEY).any():raise ValueError("Duplicate historical market days")
    fresh=new_prices_df[new_prices_df.Data_Source.isin(["LIVE_API","GOVT_BACKUP_API"])][FIELDS].copy()
    fresh["Arrival_Date"]=fresh.Arrival_Date.map(iso_day)
    price=pd.to_numeric(fresh.Modal_Price,errors="coerce")
    fresh=fresh[fresh.Arrival_Date.between("2000-01-01",today()) & price.gt(0) & price.map(math.isfinite)]
    if fresh.empty:return 0
    fresh=fresh.drop_duplicates(KEY)
    new=fresh[~pd.MultiIndex.from_frame(fresh[KEY]).isin(pd.MultiIndex.from_frame(history[KEY]))].copy()
    if new.empty:return 0
    new["Arrival_Date"]=pd.to_datetime(new.Arrival_Date,format="%Y-%m-%d").dt.strftime("%d/%m/%Y")
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as out:
        tmp=Path(out.name)
    try:
        pd.concat([hist,new],ignore_index=True).to_csv(tmp,index=False)
        os.replace(tmp,path)
    finally:
        tmp.unlink(missing_ok=True)
    return len(new)


if __name__=="__main__":
    rows=get_all_crops_current_prices()
    if rows.empty:raise SystemExit("No online observations received. Existing master preserved.")
    print(rows.groupby(["Provider","Arrival_Date"]).size())
    print("New market days:",update_master_csv_with_live(rows))
