
# market_data_adapter.py

import pandas as pd

from market_intelligence.src.agent import MASTER_CSV

from market_intelligence.src.live_prices import (
    get_current_prices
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

    crop_hist = prepare_price_dates(crop_hist)

    # Count historical observations
    market_counts = crop_hist.groupby(
        ["District", "Market"]
    ).size()

    active_markets = market_counts[
        market_counts >= min_historical_records
    ].index.tolist()

    if not active_markets:
        return []

    # Fetch prices once using Member 1's module
    current_df = get_current_prices(
        crop_clean,
        hist_df=hist_df
    )

    if not current_df.empty:

        current_df = prepare_price_dates(
            current_df
        )

        # Keep only genuine live observations
        if "Data_Source" in current_df.columns:

            current_df = current_df[
                current_df["Data_Source"]
                .astype(str)
                .str.strip()
                .str.upper()
                .eq("LIVE_API")
            ]

        else:

            current_df = pd.DataFrame()

    mandi_results = []

    for district, market_name in active_markets:

        m_hist = crop_hist[
            (crop_hist["District"] == district)
            & (crop_hist["Market"] == market_name)
        ]

        m_curr = pd.DataFrame()

        if not current_df.empty:

            m_curr = current_df[
                (
                    current_df["District"]
                    .astype(str)
                    .str.strip()
                    .str.casefold()
                    == str(district).strip().casefold()
                )
                & (
                    current_df["Market"]
                    .astype(str)
                    .str.strip()
                    .str.casefold()
                    == str(market_name).strip().casefold()
                )
            ]

        # Select the latest live price
        if not m_curr.empty:

            latest_row = m_curr.iloc[-1]

            data_source = "LIVE_API"

        else:

            # Select correctly sorted historical price
            latest_row = m_hist.iloc[-1]

            data_source = "HISTORICAL_FALLBACK"

        # IMPORTANT: Keep this inside the for loop
        mandi_results.append({
            "mandi_name": str(market_name),

            "district": str(district),

            "current_modal_price": float(
                latest_row["Modal_Price"]
            ),

            "latest_date": latest_row[
                "_parsed_date"
            ].date().isoformat(),

            "data_source": data_source,

            "historical_records_count": len(m_hist)
        })

    # IMPORTANT: Return only after processing all mandis
    return mandi_results
