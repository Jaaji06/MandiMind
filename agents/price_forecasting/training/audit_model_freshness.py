
"""
Audit model freshness for all multi-series forecasting artifacts.

Compares each model metadata end_date against the latest matching
commodity-market observations in the current master CSV.

Read-only audit: does not retrain or overwrite model artifacts.
"""

from pathlib import Path
import json
import sys
import re

import pandas as pd


# ---------------------------------------------------------
# PATHS
# ---------------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[3]

MASTER_CSV = (
    PROJECT_ROOT
    / "market_intelligence"
    / "data"
    / "combined_mandi_master.csv"
)

MODELS_DIR = (
    PROJECT_ROOT
    / "agents"
    / "price_forecasting"
    / "models"
    / "multi_series"
)

OUTPUT_CSV = (
    PROJECT_ROOT
    / "agents"
    / "price_forecasting"
    / "results"
    / "multi_series"
    / "model_freshness_audit.csv"
)

SUMMARY_CSV = (
    PROJECT_ROOT
    / "agents"
    / "price_forecasting"
    / "results"
    / "multi_series"
    / "multi_series_model_summary.csv"
)


# ---------------------------------------------------------
# MARKET ALIAS SUPPORT
# ---------------------------------------------------------

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

try:
    from agents.price_forecasting.forecast_calendar_adapter import (
        get_master_market_name,
    )
except ImportError:
    get_master_market_name = None


# ---------------------------------------------------------
# NORMALIZATION
# ---------------------------------------------------------

def normalize_text(value):
    """Normalize text for case-insensitive matching."""
    value = str(value).strip().lower()
    value = re.sub(r"\s+", " ", value)
    return value


def normalize_market(value):
    """Normalize market names, ignoring APMC suffix and punctuation."""
    value = normalize_text(value)

    value = re.sub(r"\bapmc\b", "", value)
    value = re.sub(r"[^a-z0-9]+", " ", value)

    return " ".join(value.split()).strip()


def normalize_commodity(value):
    """Normalize commodity names while retaining meaningful words."""
    value = normalize_text(value)
    value = re.sub(r"[^a-z0-9]+", "", value)
    return value


# ---------------------------------------------------------
# LOAD MASTER DATA
# ---------------------------------------------------------

def load_master_data():
    if not MASTER_CSV.exists():
        raise FileNotFoundError(
            f"Master CSV not found: {MASTER_CSV}"
        )

    df = pd.read_csv(MASTER_CSV, dtype=str)

    required = {
        "Commodity",
        "Market",
        "Arrival_Date",
        "Modal_Price",
    }

    missing = required - set(df.columns)

    if missing:
        raise ValueError(
            f"Master CSV missing columns: {sorted(missing)}"
        )

    df["Arrival_Date"] = pd.to_datetime(
        df["Arrival_Date"],
        format="mixed",
        dayfirst=True,
        errors="coerce",
    )

    df["Modal_Price"] = pd.to_numeric(
        df["Modal_Price"],
        errors="coerce",
    )

    df = df[
        df["Arrival_Date"].notna()
        & df["Modal_Price"].notna()
        & (df["Modal_Price"] > 0)
    ].copy()

    df["_commodity_key"] = df["Commodity"].apply(
        normalize_commodity
    )

    df["_market_key"] = df["Market"].apply(
        normalize_market
    )

    return df


# ---------------------------------------------------------
# MARKET NAME MAPPING
# ---------------------------------------------------------

def get_canonical_market(metadata_market):
    """
    Convert legacy Member 2 market names to current master
    market names using the calendar adapter alias mapping.
    """
    if get_master_market_name is not None:
        try:
            return get_master_market_name(metadata_market)
        except Exception:
            pass

    return metadata_market


# ---------------------------------------------------------
# MATCH ONE SERIES
# ---------------------------------------------------------

def find_master_series(master, commodity, market):
    canonical_market = get_canonical_market(market)

    commodity_key = normalize_commodity(commodity)
    market_key = normalize_market(canonical_market)

    matched = master[
        (master["_commodity_key"] == commodity_key)
        & (master["_market_key"] == market_key)
    ].copy()

    # Fallback: match market first, then allow commodity
    # punctuation/spacing variations.
    if matched.empty:
        market_rows = master[
            master["_market_key"] == market_key
        ]

        if not market_rows.empty:
            available_commodities = (
                market_rows["Commodity"]
                .dropna()
                .unique()
                .tolist()
            )

            print(
                f"  Commodity exact match failed for "
                f"{commodity} / {market}"
            )
            print(
                f"  Commodities at matched market: "
                f"{available_commodities}"
            )

    return matched, canonical_market


# ---------------------------------------------------------
# AUDIT
# ---------------------------------------------------------

def main():
    print("=" * 70)
    print("MANDIMIND MODEL FRESHNESS AUDIT")
    print("=" * 70)

    if not MODELS_DIR.exists():
        raise FileNotFoundError(
            f"Models directory not found: {MODELS_DIR}"
        )

    master = load_master_data()

    metadata_files = sorted(
        MODELS_DIR.glob("*_metadata.json")
    )

    if not SUMMARY_CSV.exists():
        raise FileNotFoundError(
            f"Model summary not found: {SUMMARY_CSV}"
        )

    active_summary = pd.read_csv(SUMMARY_CSV)

    active_series = set(
        zip(
            active_summary["Commodity"].apply(normalize_commodity),
            active_summary["Market"].apply(normalize_market),
        )
    )

    print("Active selected series:", len(active_series))

    print("Master rows:", len(master))
    print(
        "Latest master date:",
        master["Arrival_Date"].max().date()
    )
    print("Metadata files:", len(metadata_files))

    results = []

    for metadata_path in metadata_files:
        try:
            with open(
                metadata_path,
                "r",
                encoding="utf-8",
            ) as file:
                metadata = json.load(file)

            commodity = metadata.get("commodity", "")
            market = metadata.get("market", "")
            model_end_value = metadata.get("end_date")

            series_key = (
                normalize_commodity(commodity),
                normalize_market(market),
            )

            if series_key not in active_series:
                results.append({
                    "Commodity": commodity,
                    "Market": market,
                    "Metadata_End_Date": model_end_value,
                    "Latest_Master_Date": None,
                    "Newer_Observations": 0,
                    "Newer_Unique_Dates": 0,
                    "Status": "LEGACY_INACTIVE",
                    "Metadata_File": metadata_path.name,
                })
                continue

            model_end = pd.to_datetime(
                model_end_value,
                errors="coerce",
            )

            if pd.isna(model_end):
                results.append({
                    "Commodity": commodity,
                    "Market": market,
                    "Metadata_End_Date": model_end_value,
                    "Latest_Master_Date": None,
                    "Newer_Observations": None,
                    "Newer_Unique_Dates": None,
                    "Status": "MISSING_METADATA_END_DATE",
                    "Metadata_File": metadata_path.name,
                })
                continue

            model_end = model_end.normalize()

            matched, canonical_market = find_master_series(
                master,
                commodity,
                market,
            )

            if matched.empty:
                results.append({
                    "Commodity": commodity,
                    "Market": market,
                    "Canonical_Master_Market": canonical_market,
                    "Metadata_End_Date": model_end.date(),
                    "Latest_Master_Date": None,
                    "Newer_Observations": None,
                    "Newer_Unique_Dates": None,
                    "Status": "MASTER_SERIES_NOT_FOUND",
                    "Metadata_File": metadata_path.name,
                })
                continue

            latest_master_date = matched["Arrival_Date"].max()

            newer = matched[
                matched["Arrival_Date"] > model_end
            ]

            newer_observations = len(newer)

            newer_unique_dates = (
                newer["Arrival_Date"].dt.date.nunique()
            )

            if latest_master_date > model_end:
                status = "RETRAIN_CANDIDATE"
            else:
                status = "UP_TO_DATE_WITH_MASTER"

            results.append({
                "Commodity": commodity,
                "Market": market,
                "Canonical_Master_Market": canonical_market,
                "Metadata_End_Date": model_end.date(),
                "Latest_Master_Date": latest_master_date.date(),
                "Newer_Observations": newer_observations,
                "Newer_Unique_Dates": newer_unique_dates,
                "Status": status,
                "Metadata_File": metadata_path.name,
            })

        except Exception as exc:
            results.append({
                "Commodity": metadata_path.stem,
                "Market": None,
                "Status": "AUDIT_ERROR",
                "Error": str(exc),
                "Metadata_File": metadata_path.name,
            })

    report = pd.DataFrame(results)

    if not report.empty:
        report = report.sort_values(
            by=["Status", "Commodity", "Market"],
            na_position="last",
        )

    OUTPUT_CSV.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    report.to_csv(
        OUTPUT_CSV,
        index=False,
    )

    print("\n" + "=" * 70)
    print("AUDIT SUMMARY")
    print("=" * 70)

    print("Total metadata files:", len(metadata_files))

    if not report.empty and "Status" in report.columns:
        print(
            report["Status"]
            .value_counts()
            .to_string()
        )

    print("\nSERIES WITH NEWER MASTER DATA")
    print("-" * 70)

    candidates = report[
        report["Status"] == "RETRAIN_CANDIDATE"
    ]

    if candidates.empty:
        print("No series have newer observations.")
    else:
        columns = [
            "Commodity",
            "Market",
            "Metadata_End_Date",
            "Latest_Master_Date",
            "Newer_Observations",
            "Newer_Unique_Dates",
        ]

        print(
            candidates[columns].to_string(
                index=False
            )
        )

    print("\nSaved report:")
    print(OUTPUT_CSV)

    print("\nAudit complete. No models were changed.")


if __name__ == "__main__":
    main()
