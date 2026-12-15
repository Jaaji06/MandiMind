
from pathlib import Path
import pandas as pd
import numpy as np

# ---------------------------------------------------------
# PATHS
# ---------------------------------------------------------

ROOT = Path(__file__).resolve().parents[3]

MASTER_FILE = ROOT / "market_intelligence" / "data" / "combined_mandi_master.csv"

RESULTS_DIR = ROOT / "agents" / "price_forecasting" / "results" / "multi_series"

SUMMARY_FILE = RESULTS_DIR / "multi_series_model_summary.csv"
BLOCKS_FILE = RESULTS_DIR / "multi_series_holdout_blocks.csv"

OUTPUT_FILE = RESULTS_DIR / "data_quality_audit.csv"
BLOCK_AUDIT_FILE = RESULTS_DIR / "holdout_calendar_audit.csv"

RESULTS_DIR.mkdir(parents=True, exist_ok=True)


# ---------------------------------------------------------
# HELPER FUNCTIONS
# ---------------------------------------------------------

def canonical_market(value):
    """Treat 'Kolar' and 'Kolar APMC' as the same market."""
    value = str(value).strip()
    value = pd.Series([value]).str.replace(
        r"\s+APMC$", "", case=False, regex=True
    ).iloc[0]
    return value.strip()


def normalise_columns(df):
    df.columns = [
        str(column).strip().replace(" ", "_")
        for column in df.columns
    ]
    return df


def safe_number(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        return np.nan


# ---------------------------------------------------------
# LOAD FILES
# ---------------------------------------------------------

print("\n========== MANDIMIND DATA QUALITY AUDIT ==========\n")

for file in [MASTER_FILE, SUMMARY_FILE, BLOCKS_FILE]:
    if not file.exists():
        raise FileNotFoundError(f"Required file not found: {file}")

master = normalise_columns(pd.read_csv(MASTER_FILE))
summary = pd.read_csv(SUMMARY_FILE)
blocks = pd.read_csv(BLOCKS_FILE)

required_master = [
    "Commodity", "Market", "Arrival_Date", "Modal_Price"
]

for column in required_master:
    if column not in master.columns:
        raise ValueError(f"Missing master dataset column: {column}")

required_summary = ["Commodity", "Market", "Selected_Model"]

for column in required_summary:
    if column not in summary.columns:
        raise ValueError(f"Missing summary column: {column}")


# ---------------------------------------------------------
# CLEAN MASTER DATA
# ---------------------------------------------------------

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

# Exclude future-dated observations.
today = pd.Timestamp.today().normalize()
master = master[master["Arrival_Date"] <= today].copy()

# Aggregate multiple records on the same crop-market-date.
master = (
    master.groupby(
        ["Commodity", "Market", "Arrival_Date"],
        as_index=False
    )["Modal_Price"]
    .median()
)

master = master.sort_values(
    ["Commodity", "Market", "Arrival_Date"]
)

print(f"Clean observations: {len(master):,}")
print(f"Selected series: {len(summary)}")


# ---------------------------------------------------------
# PREPARE SELECTED SERIES
# ---------------------------------------------------------

summary["Commodity"] = summary["Commodity"].astype(str).str.strip()
summary["Market"] = summary["Market"].apply(canonical_market)

audit_rows = []

for _, selected in summary.iterrows():

    crop = selected["Commodity"]
    market = selected["Market"]

    series = master[
        (master["Commodity"] == crop) &
        (master["Market"] == market)
    ].copy()

    series = series.sort_values("Arrival_Date").reset_index(drop=True)

    if series.empty:
        audit_rows.append({
            "Commodity": crop,
            "Market": market,
            "Data_Found": False,
            "Audit_Status": "DATA NOT FOUND"
        })
        continue

    dates = series["Arrival_Date"]
    prices = series["Modal_Price"]

    # -----------------------------------------------------
    # BASIC STATISTICS
    # -----------------------------------------------------

    observation_count = len(series)
    date_span = (dates.max() - dates.min()).days + 1

    date_gaps = dates.diff().dt.days.dropna()

    median_gap = date_gaps.median() if len(date_gaps) else np.nan
    max_gap = date_gaps.max() if len(date_gaps) else np.nan

    one_day_intervals = (
        (date_gaps == 1).mean() * 100
        if len(date_gaps) else np.nan
    )

    gaps_over_7 = int((date_gaps > 7).sum())
    gaps_over_30 = int((date_gaps > 30).sum())

    # Calendar days between observations that are not represented
    # in the dataset. These are not automatically missing trading days.
    unobserved_calendar_days = int(
        (date_gaps - 1).clip(lower=0).sum()
    )

    # -----------------------------------------------------
    # PRICE STATISTICS
    # -----------------------------------------------------

    price_mean = prices.mean()
    price_std = prices.std()
    price_min = prices.min()
    price_max = prices.max()

    price_cv = (
        price_std / price_mean * 100
        if price_mean else np.nan
    )

    unique_prices = prices.nunique()

    # -----------------------------------------------------
    # DEVELOPMENT DATA CHECK
    # -----------------------------------------------------

    split_index = int(observation_count * 0.80)
    development_prices = prices.iloc[:split_index]

    development_unique_prices = development_prices.nunique()

    development_std = development_prices.std()

    development_changes = development_prices.pct_change().dropna()

    development_unchanged_pct = (
        (development_changes == 0).mean() * 100
        if len(development_changes) else np.nan
    )

    # -----------------------------------------------------
    # PRICE CHANGE CHECKS
    # -----------------------------------------------------

    price_changes = prices.pct_change().replace(
        [np.inf, -np.inf], np.nan
    ).dropna()

    absolute_changes = price_changes.abs() * 100

    changes_over_50 = int((absolute_changes > 50).sum())
    changes_over_100 = int((absolute_changes > 100).sum())

    maximum_change_pct = (
        absolute_changes.max()
        if len(absolute_changes) else np.nan
    )

    # -----------------------------------------------------
    # QUALITY FLAGS
    # -----------------------------------------------------

    flags = []

    if observation_count < 300:
        flags.append("LOW OBSERVATION COUNT")

    if date_span < 365:
        flags.append("SHORT DATE COVERAGE")

    if unique_prices <= 1:
        flags.append("CONSTANT PRICE SERIES")

    if development_unique_prices <= 1:
        flags.append("CONSTANT DEVELOPMENT PRICES")

    if pd.notna(development_unchanged_pct):
        if development_unchanged_pct >= 80:
            flags.append("MOST DEVELOPMENT PRICES UNCHANGED")

    if pd.notna(max_gap) and max_gap > 30:
        flags.append("VERY LONG OBSERVATION GAP")

    if gaps_over_7 > 0:
        flags.append("GAPS OVER 7 DAYS")

    if gaps_over_30 > 0:
        flags.append("GAPS OVER 30 DAYS")

    if changes_over_100 > 0:
        flags.append("PRICE CHANGES OVER 100%")

    elif changes_over_50 > 0:
        flags.append("PRICE CHANGES OVER 50%")

    if not flags:
        flags.append("NO MAJOR AUTOMATED FLAGS")

    # -----------------------------------------------------
    # STORE RESULTS
    # -----------------------------------------------------

    audit_rows.append({
        "Commodity": crop,
        "Market": market,
        "Data_Found": True,

        "Selected_Model": selected.get("Selected_Model", ""),

        "Observations": observation_count,
        "Original_Summary_Observations": selected.get(
            "Observations", np.nan
        ),

        "Start_Date": dates.min().date(),
        "End_Date": dates.max().date(),
        "Calendar_Span_Days": date_span,

        "Unique_Prices": unique_prices,
        "Development_Unique_Prices": development_unique_prices,
        "Development_Std": development_std,
        "Development_Unchanged_Price_Percent": development_unchanged_pct,

        "Mean_Price": price_mean,
        "Std_Price": price_std,
        "Price_CV_Percent": price_cv,
        "Minimum_Price": price_min,
        "Maximum_Price": price_max,

        "Median_Observation_Gap_Days": median_gap,
        "Maximum_Observation_Gap_Days": max_gap,
        "One_Day_Intervals_Percent": one_day_intervals,
        "Gaps_Over_7_Days": gaps_over_7,
        "Gaps_Over_30_Days": gaps_over_30,
        "Unobserved_Calendar_Days": unobserved_calendar_days,

        "Price_Changes_Over_50_Percent": changes_over_50,
        "Price_Changes_Over_100_Percent": changes_over_100,
        "Maximum_Absolute_Price_Change_Percent": maximum_change_pct,

        "Audit_Flags": "; ".join(flags)
    })


# ---------------------------------------------------------
# SAVE SERIES AUDIT
# ---------------------------------------------------------

audit = pd.DataFrame(audit_rows)

audit.to_csv(OUTPUT_FILE, index=False)

print("\n========== SERIES DATA QUALITY RESULTS ==========\n")

print(f"Series audited: {len(audit)}")
print(f"Series with data: {audit['Data_Found'].sum()}")

if "Audit_Flags" in audit.columns:
    flagged = audit[
        audit["Audit_Flags"] != "NO MAJOR AUTOMATED FLAGS"
    ]

    print(f"Series with one or more flags: {len(flagged)}")

    print("\nSERIES REQUIRING REVIEW:\n")

    for _, row in flagged.iterrows():
        print(
            f"{row['Commodity']} - {row['Market']}: "
            f"{row['Audit_Flags']}"
        )


# ---------------------------------------------------------
# HOLDOUT CALENDAR AUDIT
# ---------------------------------------------------------

blocks["Commodity"] = blocks["Commodity"].astype(str).str.strip()
blocks["Market"] = blocks["Market"].apply(canonical_market)

blocks["Start_Date"] = pd.to_datetime(
    blocks["Start_Date"], errors="coerce"
)

blocks["End_Date"] = pd.to_datetime(
    blocks["End_Date"], errors="coerce"
)

blocks["Calendar_Span_Days"] = (
    blocks["End_Date"] - blocks["Start_Date"]
).dt.days

calendar_audit = (
    blocks.groupby(["Commodity", "Market"])
    .agg(
        Holdout_Blocks=("Block", "count"),
        Median_Block_Calendar_Span_Days=(
            "Calendar_Span_Days", "median"
        ),
        Maximum_Block_Calendar_Span_Days=(
            "Calendar_Span_Days", "max"
        ),
        Blocks_Over_90_Days=(
            "Calendar_Span_Days",
            lambda x: int((x > 90).sum())
        ),
        Blocks_Over_180_Days=(
            "Calendar_Span_Days",
            lambda x: int((x > 180).sum())
        )
    )
    .reset_index()
)

calendar_audit.to_csv(BLOCK_AUDIT_FILE, index=False)

print("\n========== HOLDOUT CALENDAR AUDIT ==========\n")

print(
    f"Total holdout blocks: {len(blocks)}"
)

print(
    "Blocks spanning over 90 calendar days: "
    f"{(blocks['Calendar_Span_Days'] > 90).sum()}"
)

print(
    "Blocks spanning over 180 calendar days: "
    f"{(blocks['Calendar_Span_Days'] > 180).sum()}"
)

print("\nLONGEST HOLDOUT BLOCKS:\n")

print(
    blocks.sort_values(
        "Calendar_Span_Days", ascending=False
    )[
        [
            "Commodity",
            "Market",
            "Block",
            "Observations",
            "Start_Date",
            "End_Date",
            "Calendar_Span_Days"
        ]
    ].head(10).to_string(index=False)
)


# ---------------------------------------------------------
# SPECIAL COCONUT-BANGALORE CHECK
# ---------------------------------------------------------

print("\n========== COCONUT - BANGALORE CHECK ==========\n")

coconut = audit[
    (audit["Commodity"].str.contains(
        "Coconut", case=False, na=False
    )) &
    (audit["Market"].str.contains(
        "Bangalore", case=False, na=False
    ))
]

if not coconut.empty:
    print(
        coconut[
            [
                "Observations",
                "Development_Unique_Prices",
                "Development_Std",
                "Development_Unchanged_Price_Percent",
                "Audit_Flags"
            ]
        ].to_string(index=False)
    )
else:
    print("Coconut - Bangalore was not found in the audit.")


# ---------------------------------------------------------
# FINAL OUTPUT
# ---------------------------------------------------------

print("\n========== AUDIT COMPLETED ==========\n")

print(f"Series audit: {OUTPUT_FILE}")
print(f"Calendar audit: {BLOCK_AUDIT_FILE}")

print(
    "\nNOTE: Automated flags indicate records requiring review. "
    "They do not prove that a price is incorrect or that a "
    "calendar date should have had a market observation."
)
