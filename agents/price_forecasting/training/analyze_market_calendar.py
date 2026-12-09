
import os
import pandas as pd

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

DATA_PATH = os.path.join(
    BASE_DIR,
    "eda_outputs",
    "selected_crop_market_series.csv"
)

df = pd.read_csv(DATA_PATH)

df["arrival_date"] = pd.to_datetime(df["arrival_date"])

df = df.sort_values("arrival_date").reset_index(drop=True)

# ------------------------------------------------
# 1. Observations by weekday
# ------------------------------------------------

print("\n========== WEEKDAY DISTRIBUTION ==========\n")

weekday_counts = (
    df["arrival_date"]
    .dt.day_name()
    .value_counts()
    .reindex(
        [
            "Monday", "Tuesday", "Wednesday",
            "Thursday", "Friday", "Saturday", "Sunday"
        ],
        fill_value=0
    )
)

print(weekday_counts.to_string())

print("\nTotal observations:", weekday_counts.sum())

# ------------------------------------------------
# 2. Gaps between consecutive observations
# ------------------------------------------------

df["gap_days"] = df["arrival_date"].diff().dt.days

print("\n========== GAP DISTRIBUTION ==========\n")

gap_counts = df["gap_days"].value_counts().sort_index()

print(gap_counts.to_string())

# ------------------------------------------------
# 3. Gaps greater than one day
# ------------------------------------------------

print("\n========== LARGER GAPS ==========\n")

large_gaps = df[df["gap_days"] > 1].copy()

print("Number of larger gaps:", len(large_gaps))

print(
    large_gaps[
        ["arrival_date", "gap_days"]
    ].head(30).to_string(index=False)
)

# ------------------------------------------------
# 4. Weekday of dates before larger gaps
# ------------------------------------------------

print("\n========== WEEKDAY BEFORE EACH GAP ==========\n")

large_gaps["previous_date"] = (
    large_gaps["arrival_date"]
    - pd.to_timedelta(large_gaps["gap_days"], unit="D")
)

large_gaps["previous_weekday"] = (
    large_gaps["previous_date"].dt.day_name()
)

print(
    large_gaps["previous_weekday"]
    .value_counts()
    .to_string()
)

# ------------------------------------------------
# 5. Save analysis
# ------------------------------------------------

output_path = os.path.join(
    BASE_DIR,
    "results",
    "market_calendar_analysis.csv"
)

large_gaps.to_csv(output_path, index=False)

print("\nCalendar analysis saved to:", output_path)
