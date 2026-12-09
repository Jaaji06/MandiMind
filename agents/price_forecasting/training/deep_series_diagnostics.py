
from pathlib import Path
import pandas as pd
import numpy as np

# =========================================================
# MANDIMIND - DEEP MULTI-SERIES DIAGNOSTICS
# =========================================================

ROOT = Path(__file__).resolve().parents[3]

MASTER_FILE = (
    ROOT / "market_intelligence" / "data"
    / "combined_mandi_master.csv"
)

SUMMARY_FILE = (
    ROOT / "agents" / "price_forecasting" / "results"
    / "multi_series" / "multi_series_model_summary.csv"
)

OUTPUT_DIR = (
    ROOT / "agents" / "price_forecasting" / "results"
    / "multi_series"
)

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

REPEATED_FILE = OUTPUT_DIR / "repeated_price_analysis.csv"
EXTREME_FILE = OUTPUT_DIR / "extreme_price_changes.csv"
GAPS_FILE = OUTPUT_DIR / "long_gap_analysis.csv"
SUMMARY_OUTPUT = OUTPUT_DIR / "deep_diagnostics_summary.csv"

# Screening thresholds, not automatic deletion rules.
GAP_WARNING_DAYS = 7
EXTREME_CHANGE_PERCENT = 50
TOP_EXTREMES_PER_SERIES = 20


# =========================================================
# HELPERS
# =========================================================

def normalise_columns(df):
    df.columns = [
        str(c).strip().replace(" ", "_")
        for c in df.columns
    ]
    return df


def canonical_market(value):
    value = str(value).strip()
    if value.lower().endswith(" apmc"):
        value = value[:-5].strip()
    return value


def find_column(df, candidates):
    lookup = {str(c).lower(): c for c in df.columns}

    for candidate in candidates:
        if candidate.lower() in lookup:
            return lookup[candidate.lower()]

    raise ValueError(
        f"Could not find any of {candidates}. "
        f"Available columns: {list(df.columns)}"
    )


def safe_pct_change(previous, current):
    if pd.isna(previous) or previous == 0:
        return np.nan
    return ((current - previous) / abs(previous)) * 100


def price_run_table(series):
    """
    Find consecutive identical recorded prices.
    A run is based on consecutive observations, not calendar days.
    """
    prices = series["Modal_Price"].to_numpy()
    dates = series["Arrival_Date"].to_numpy()

    if len(prices) == 0:
        return []

    results = []
    start = 0

    for i in range(1, len(prices) + 1):
        if i == len(prices) or prices[i] != prices[start]:
            run_length = i - start

            if run_length >= 2:
                results.append({
                    "Repeated_Price": prices[start],
                    "Run_Observations": run_length,
                    "Start_Date": pd.Timestamp(dates[start]).date(),
                    "End_Date": pd.Timestamp(dates[i - 1]).date(),
                    "Calendar_Span_Days": (
                        pd.Timestamp(dates[i - 1])
                        - pd.Timestamp(dates[start])
                    ).days
                })

            start = i

    return results


# =========================================================
# LOAD SELECTED SERIES AND MASTER DATA
# =========================================================

print("\n========== MANDIMIND DEEP SERIES DIAGNOSTICS ==========\n")

if not MASTER_FILE.exists():
    raise FileNotFoundError(MASTER_FILE)

if not SUMMARY_FILE.exists():
    raise FileNotFoundError(SUMMARY_FILE)

master = normalise_columns(pd.read_csv(MASTER_FILE))
selected = pd.read_csv(SUMMARY_FILE)

commodity_col = find_column(master, ["Commodity"])
market_col = find_column(master, ["Market"])
date_col = find_column(master, ["Arrival_Date", "ArrivalDate"])
price_col = find_column(master, ["Modal_Price", "ModalPrice"])

selected_commodity_col = find_column(selected, ["Commodity"])
selected_market_col = find_column(selected, ["Market"])

master = master.rename(columns={
    commodity_col: "Commodity",
    market_col: "Market",
    date_col: "Arrival_Date",
    price_col: "Modal_Price"
})

selected = selected.rename(columns={
    selected_commodity_col: "Commodity",
    selected_market_col: "Market"
})

master["Commodity"] = master["Commodity"].astype(str).str.strip()
master["Market"] = master["Market"].apply(canonical_market)
master["Arrival_Date"] = pd.to_datetime(
    master["Arrival_Date"],
    format="mixed",
    errors="coerce"
)
master["Modal_Price"] = pd.to_numeric(
    master["Modal_Price"],
    errors="coerce"
)

master = master.dropna(
    subset=["Commodity", "Market", "Arrival_Date", "Modal_Price"]
)

master = master[master["Modal_Price"] > 0].copy()

today = pd.Timestamp.today().normalize()
master = master[master["Arrival_Date"] <= today].copy()

# One price per crop-market-date, using median if source
# contains multiple records for the same combination.
master = (
    master.groupby(
        ["Commodity", "Market", "Arrival_Date"],
        as_index=False
    )["Modal_Price"]
    .median()
    .sort_values(
        ["Commodity", "Market", "Arrival_Date"]
    )
    .reset_index(drop=True)
)

selected["Commodity"] = selected["Commodity"].astype(str).str.strip()
selected["Market"] = selected["Market"].apply(canonical_market)

print(f"Clean master observations: {len(master):,}")
print(f"Selected crop-market series: {len(selected)}")


# =========================================================
# OUTPUT COLLECTIONS
# =========================================================

repeated_rows = []
extreme_rows = []
gap_rows = []
summary_rows = []


# =========================================================
# PROCESS EACH SELECTED SERIES
# =========================================================

for _, selection in selected.iterrows():

    crop = selection["Commodity"]
    market = selection["Market"]

    series = master[
        (master["Commodity"] == crop) &
        (master["Market"] == market)
    ].copy()

    series = series.sort_values("Arrival_Date").reset_index(drop=True)

    print(f"\nProcessing: {crop} - {market}")

    if series.empty:
        summary_rows.append({
            "Commodity": crop,
            "Market": market,
            "Data_Found": False
        })
        print("  WARNING: No observations found.")
        continue

    dates = series["Arrival_Date"]
    prices = series["Modal_Price"]

    # -----------------------------------------------------
    # A. REPEATED PRICE RUNS
    # -----------------------------------------------------

    runs = price_run_table(series)

    for run in runs:
        repeated_rows.append({
            "Commodity": crop,
            "Market": market,
            **run
        })

    repeated_runs = [
        r for r in runs if r["Run_Observations"] >= 3
    ]

    longest_run = max(
        [r["Run_Observations"] for r in runs],
        default=1
    )

    longest_run_calendar_days = max(
        [r["Calendar_Span_Days"] for r in runs],
        default=0
    )

    # -----------------------------------------------------
    # B. EXTREME PRICE CHANGES
    # -----------------------------------------------------

    changes = []

    for i in range(1, len(series)):

        previous_price = float(prices.iloc[i - 1])
        current_price = float(prices.iloc[i])

        previous_date = dates.iloc[i - 1]
        current_date = dates.iloc[i]

        elapsed_days = (current_date - previous_date).days

        change_pct = safe_pct_change(
            previous_price,
            current_price
        )

        if pd.isna(change_pct):
            continue

        changes.append({
            "Commodity": crop,
            "Market": market,
            "Previous_Date": previous_date.date(),
            "Current_Date": current_date.date(),
            "Previous_Price": previous_price,
            "Current_Price": current_price,
            "Absolute_Price_Change": abs(
                current_price - previous_price
            ),
            "Signed_Change_Percent": change_pct,
            "Absolute_Change_Percent": abs(change_pct),
            "Elapsed_Days": elapsed_days,
            "Price_Increase": current_price > previous_price
        })

    changes_df = pd.DataFrame(changes)

    if not changes_df.empty:
        # Keep all changes above the screening threshold,
        # plus the largest changes even if below the threshold.
        extreme_df = changes_df[
            changes_df["Absolute_Change_Percent"]
            >= EXTREME_CHANGE_PERCENT
        ].copy()

        top_df = changes_df.nlargest(
            TOP_EXTREMES_PER_SERIES,
            "Absolute_Change_Percent"
        )

        extreme_df = pd.concat(
            [extreme_df, top_df],
            ignore_index=True
        ).drop_duplicates(
            subset=["Previous_Date", "Current_Date"]
        )

        extreme_df = extreme_df.sort_values(
            "Absolute_Change_Percent",
            ascending=False
        )

        # Attach the next recorded price for context.
        for _, change in extreme_df.iterrows():

            current_index = series.index[
                series["Arrival_Date"].dt.date
                == change["Current_Date"]
            ]

            next_price = np.nan
            next_date = pd.NaT

            if len(current_index):
                idx = current_index[0] + 1

                if idx < len(series):
                    next_price = float(
                        series.loc[idx, "Modal_Price"]
                    )
                    next_date = series.loc[idx, "Arrival_Date"]

            extreme_rows.append({
                **change.to_dict(),
                "Next_Date": (
                    next_date.date()
                    if pd.notna(next_date) else None
                ),
                "Next_Price": next_price
            })

    extreme_count = (
        int(
            (
                changes_df["Absolute_Change_Percent"]
                >= EXTREME_CHANGE_PERCENT
            ).sum()
        )
        if not changes_df.empty else 0
    )

    maximum_change = (
        changes_df["Absolute_Change_Percent"].max()
        if not changes_df.empty else np.nan
    )

    # -----------------------------------------------------
    # C. LONG OBSERVATION GAPS
    # -----------------------------------------------------

    gaps = []

    for i in range(1, len(series)):

        previous_date = dates.iloc[i - 1]
        current_date = dates.iloc[i]

        gap_days = (current_date - previous_date).days

        if gap_days > GAP_WARNING_DAYS:

            previous_price = float(prices.iloc[i - 1])
            current_price = float(prices.iloc[i])

            gaps.append({
                "Commodity": crop,
                "Market": market,
                "Previous_Date": previous_date.date(),
                "Next_Date": current_date.date(),
                "Gap_Days": gap_days,
                "Previous_Price": previous_price,
                "Next_Price": current_price,
                "Price_Change": current_price - previous_price,
                "Price_Change_Percent": safe_pct_change(
                    previous_price,
                    current_price
                )
            })

    for gap in gaps:
        gap_rows.append(gap)

    gap_days_list = [
        g["Gap_Days"] for g in gaps
    ]

    maximum_gap = max(gap_days_list, default=0)
    median_gap = (
        float(np.median(gap_days_list))
        if gap_days_list else 0
    )

    # -----------------------------------------------------
    # D. SUMMARY STATISTICS
    # -----------------------------------------------------

    interval_days = dates.diff().dt.days.dropna()

    one_day_percentage = (
        float((interval_days == 1).mean() * 100)
        if len(interval_days) else np.nan
    )

    price_changes = prices.pct_change().dropna()

    zero_change_percentage = (
        float((price_changes == 0).mean() * 100)
        if len(price_changes) else np.nan
    )

    summary_rows.append({
        "Commodity": crop,
        "Market": market,
        "Data_Found": True,
        "Observations": len(series),
        "Start_Date": dates.min().date(),
        "End_Date": dates.max().date(),
        "Unique_Prices": prices.nunique(),
        "Longest_Repeated_Price_Run": longest_run,
        "Longest_Repeated_Run_Calendar_Days": (
            longest_run_calendar_days
        ),
        "Repeated_Runs_Of_3_Or_More": len(repeated_runs),
        "Unchanged_Consecutive_Price_Percent": (
            zero_change_percentage
        ),
        "One_Day_Intervals_Percent": one_day_percentage,
        "Long_Gaps_Over_7_Days": len(gaps),
        "Maximum_Gap_Days": maximum_gap,
        "Median_Long_Gap_Days": median_gap,
        "Price_Changes_Over_50_Percent": extreme_count,
        "Maximum_Absolute_Change_Percent": maximum_change
    })


# =========================================================
# SAVE ALL REPORTS
# =========================================================

repeated_df = pd.DataFrame(repeated_rows)
extreme_df = pd.DataFrame(extreme_rows)
gaps_df = pd.DataFrame(gap_rows)
summary_df = pd.DataFrame(summary_rows)

if not repeated_df.empty:
    repeated_df = repeated_df.sort_values(
        ["Run_Observations", "Calendar_Span_Days"],
        ascending=False
    )

if not extreme_df.empty:
    extreme_df = extreme_df.sort_values(
        "Absolute_Change_Percent",
        ascending=False
    )

if not gaps_df.empty:
    gaps_df = gaps_df.sort_values(
        "Gap_Days",
        ascending=False
    )

if not summary_df.empty:
    summary_df = summary_df.sort_values(
        ["Maximum_Gap_Days", "Maximum_Absolute_Change_Percent"],
        ascending=False
    )

repeated_df.to_csv(REPEATED_FILE, index=False)
extreme_df.to_csv(EXTREME_FILE, index=False)
gaps_df.to_csv(GAPS_FILE, index=False)
summary_df.to_csv(SUMMARY_OUTPUT, index=False)


# =========================================================
# PRINT FINAL RESULTS
# =========================================================

print("\n\n========== DEEP DIAGNOSTICS SUMMARY ==========\n")

print(f"Series processed: {len(summary_df)}")
print(f"Repeated price runs: {len(repeated_df)}")
print(f"Extreme price-change records: {len(extreme_df)}")
print(f"Long observation gaps: {len(gaps_df)}")

if not summary_df.empty:

    print("\nTOP 10 SERIES BY MAXIMUM OBSERVATION GAP:\n")

    print(
        summary_df.sort_values(
            "Maximum_Gap_Days",
            ascending=False
        )[
            [
                "Commodity",
                "Market",
                "Maximum_Gap_Days",
                "Longest_Repeated_Price_Run",
                "Unchanged_Consecutive_Price_Percent"
            ]
        ].head(10).to_string(index=False)
    )

if not extreme_df.empty:

    print("\nTOP 10 EXTREME PRICE CHANGES:\n")

    print(
        extreme_df[
            [
                "Commodity",
                "Market",
                "Previous_Date",
                "Current_Date",
                "Previous_Price",
                "Current_Price",
                "Signed_Change_Percent",
                "Elapsed_Days"
            ]
        ].head(10).to_string(index=False)
    )

if not repeated_df.empty:

    print("\nTOP 10 REPEATED PRICE RUNS:\n")

    print(
        repeated_df[
            [
                "Commodity",
                "Market",
                "Repeated_Price",
                "Run_Observations",
                "Start_Date",
                "End_Date",
                "Calendar_Span_Days"
            ]
        ].head(10).to_string(index=False)
    )

# Special Coconut-Bangalore report.
print("\n========== COCONUT - BANGALORE ==========\n")

coconut_summary = summary_df[
    (summary_df["Commodity"].str.contains(
        "Coconut", case=False, na=False
    )) &
    (summary_df["Market"].str.contains(
        "Bangalore", case=False, na=False
    ))
]

if not coconut_summary.empty:
    print(coconut_summary.to_string(index=False))

    coconut_runs = repeated_df[
        (repeated_df["Commodity"].str.contains(
            "Coconut", case=False, na=False
        )) &
        (repeated_df["Market"].str.contains(
            "Bangalore", case=False, na=False
        ))
    ]

    print("\nLongest Coconut-Bangalore repeated-price runs:\n")
    print(coconut_runs.head(15).to_string(index=False))

    coconut_changes = extreme_df[
        (extreme_df["Commodity"].str.contains(
            "Coconut", case=False, na=False
        )) &
        (extreme_df["Market"].str.contains(
            "Bangalore", case=False, na=False
        ))
    ]

    print("\nCoconut-Bangalore largest price changes:\n")
    print(coconut_changes.head(15).to_string(index=False))

print("\n========== FILES GENERATED ==========\n")

print(REPEATED_FILE)
print(EXTREME_FILE)
print(GAPS_FILE)
print(SUMMARY_OUTPUT)

print(
    "\nDiagnostics completed. These are investigation reports, "
    "not automatic data-cleaning or deletion decisions."
)
