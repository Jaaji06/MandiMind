
# market_data_adapter.py

import pandas as pd

from market_intelligence.src.agent import MASTER_CSV

from market_intelligence.src.live_prices import (
    validated_csv
)


def prepare_price_dates(df):
    """
    Convert observation dates into a consistent
    datetime format and sort chronologically.
    """

    df = df.copy()

    df["_parsed_date"] = pd.to_datetime(
        df["Arrival_Date"],
        format="mixed",
        dayfirst=True,
        errors="coerce"
    )

    return df.dropna(
        subset=["_parsed_date"]
    ).sort_values("_parsed_date")


def get_all_crop_mandis(
    crop,
    min_historical_records=10
):
    """
    Collect crop-specific mandi candidates
    across all supported districts.
    """

    crop_clean = crop.strip().title()

    hist_df = pd.read_csv(MASTER_CSV)

    crop_hist = hist_df[
        hist_df["Commodity"]
        .astype(str)
        .str.strip()
        .str.casefold()
        .eq(crop_clean.casefold())
    ].copy()

    if crop_hist.empty:
        return []

    crop_hist = validated_csv(crop_hist)
    mandi_results = []
    for (district, market_name), m_hist in crop_hist.groupby(["District", "Market"]):
        if len(m_hist) < min_historical_records:
            continue
        latest_row = m_hist.iloc[-1]
        data_source = latest_row["Data_Source"]
        mandi_results.append({
            "mandi_name": str(market_name),

            "district": str(district),

            "current_modal_price": float(
                latest_row["Modal_Price"]
            ),

            "latest_date": latest_row["Arrival_Date"],

            "data_source": data_source,
            "price_provider": "CSV",

            "historical_records_count": len(m_hist)
        })

    # IMPORTANT: Return only after processing all mandis
    return mandi_results
