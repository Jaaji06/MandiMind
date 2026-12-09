
from pathlib import Path
import re
import warnings

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

from statsmodels.tsa.stattools import adfuller
from statsmodels.graphics.tsaplots import plot_acf, plot_pacf

warnings.filterwarnings("ignore")

# --------------------------------------------------
# 1. PATHS AND SETTINGS
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parents[2]

DATA_PATH = BASE_DIR / "market_intelligence" / "data" / "combined_mandi_master.csv"

OUTPUT_DIR = BASE_DIR / "agents" / "price_forecasting" / "eda_outputs"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# Leave these as None to automatically select the
# crop-mandi combination with the most observations.
SELECTED_COMMODITY = None
SELECTED_DISTRICT = None
SELECTED_MARKET = None

MIN_OBSERVATIONS = 100


# --------------------------------------------------
# 2. LOAD DATA
# --------------------------------------------------

if not DATA_PATH.exists():
    raise FileNotFoundError(
        f"Dataset not found: {DATA_PATH}\n"
        "Update DATA_PATH to the actual CSV location."
    )

df = pd.read_csv(DATA_PATH)

print("\n========== DATASET INFORMATION ==========")
print("Dataset:", DATA_PATH)
print("Shape:", df.shape)
print("\nColumns:")
print(df.columns.tolist())
print("\nFirst five rows:")
print(df.head())
print("\nData types:")
print(df.dtypes)


# --------------------------------------------------
# 3. STANDARDISE COLUMN NAMES
# --------------------------------------------------

def normalise_column_name(name):
    name = str(name).strip().lower()
    name = re.sub(r"[\s\-]+", "_", name)
    return name

df.columns = [normalise_column_name(c) for c in df.columns]

# Support common AGMARKNET column-name variations.
column_aliases = {
    "arrival_date": ["arrival_date", "date"],
    "commodity": ["commodity", "crop"],
    "district": ["district"],
    "market": ["market", "mandi"],
    "modal_price": ["modal_price", "modalprice"],
    "min_price": ["min_price", "minimum_price"],
    "max_price": ["max_price", "maximum_price"]
}

def find_column(possible_names):
    for name in possible_names:
        if name in df.columns:
            return name
    return None

required = {
    key: find_column(names)
    for key, names in column_aliases.items()
}

print("\nDetected columns:")
print(required)

for key in ["arrival_date", "commodity", "district",
            "market", "modal_price"]:
    if required[key] is None:
        raise ValueError(
            f"Could not identify the required column: {key}. "
            f"Available columns: {df.columns.tolist()}"
        )

# Rename detected columns to consistent names.
rename_map = {
    actual: standard
    for standard, actual in required.items()
    if actual is not None
}

df = df.rename(columns={v: k for k, v in rename_map.items()})


# --------------------------------------------------
# 4. DATA CLEANING
# --------------------------------------------------

df["arrival_date"] = pd.to_datetime(
    df["arrival_date"].astype("string").str.strip(),
    format="mixed",
    errors="coerce"
)

# Remove records dated after the current date
today = pd.Timestamp.today().normalize()

future_records = df[df["arrival_date"] > today]

print("Future-dated records removed:", len(future_records))

df = df[df["arrival_date"] <= today].copy()


for col in ["modal_price", "min_price", "max_price"]:
    if col in df.columns:
        df[col] = pd.to_numeric(df[col], errors="coerce")

for col in ["commodity", "district", "market"]:
    df[col] = df[col].astype("string").str.strip()

print("\n========== DATA QUALITY ==========")
print("\nMissing values:")
print(df.isnull().sum())

print("\nExact duplicate rows:", df.duplicated().sum())

print("\nInvalid dates:", df["arrival_date"].isna().sum())

print(
    "Invalid/non-positive modal prices:",
    ((df["modal_price"].isna()) | (df["modal_price"] <= 0)).sum()
)

# Keep records that have the fields required for forecasting.
df = df.dropna(
    subset=[
        "arrival_date", "commodity", "district",
        "market", "modal_price"
    ]
)

df = df[df["modal_price"] > 0].copy()


# --------------------------------------------------
# 5. STANDARDISE MARKET NAME VARIANTS
# --------------------------------------------------

def canonical_market_name(name):
    name = str(name).strip()
    name = re.sub(r"\s+", " ", name)
    name = re.sub(r"\s+APMC$", "", name, flags=re.IGNORECASE)
    return name.strip()

df["market"] = df["market"].apply(canonical_market_name)

# Standardise text casing without changing commodity meaning.
df["commodity"] = df["commodity"].str.strip()
df["district"] = df["district"].str.strip()
df["market"] = df["market"].str.strip()

print("\n========== CLEANED DATA ==========")
print("Rows after basic cleaning:", len(df))
print("Date range:", df["arrival_date"].min(), "to", df["arrival_date"].max())
print("Number of crops:", df["commodity"].nunique())
print("Number of markets:", df["market"].nunique())


# --------------------------------------------------
# 6. CROP-WISE DATA AVAILABILITY
# --------------------------------------------------

crop_counts = (
    df.groupby("commodity")
    .size()
    .reset_index(name="observations")
    .sort_values("observations", ascending=False)
)

print("\n========== CROP-WISE OBSERVATIONS ==========")
print(crop_counts.to_string(index=False))

crop_counts.to_csv(
    OUTPUT_DIR / "crop_observation_counts.csv",
    index=False
)


# --------------------------------------------------
# 7. CROP-MANDI COVERAGE
# --------------------------------------------------

group_cols = ["commodity", "district", "market"]

coverage = (
    df.groupby(group_cols)
    .agg(
        observations=("modal_price", "count"),
        first_date=("arrival_date", "min"),
        last_date=("arrival_date", "max"),
        unique_dates=("arrival_date", "nunique"),
        average_price=("modal_price", "mean"),
        minimum_price=("modal_price", "min"),
        maximum_price=("modal_price", "max")
    )
    .reset_index()
)

coverage = coverage.sort_values(
    "observations", ascending=False
)

print("\n========== TOP CROP-MANDI COMBINATIONS ==========")
print(coverage.head(30).to_string(index=False))

coverage.to_csv(
    OUTPUT_DIR / "crop_mandi_coverage.csv",
    index=False
)


# --------------------------------------------------
# 8. SELECT A CROP-MANDI COMBINATION
# --------------------------------------------------

if SELECTED_COMMODITY and SELECTED_DISTRICT and SELECTED_MARKET:
    selected = df[
        (df["commodity"].str.lower() == SELECTED_COMMODITY.lower()) &
        (df["district"].str.lower() == SELECTED_DISTRICT.lower()) &
        (df["market"].str.lower() == SELECTED_MARKET.lower())
    ].copy()
else:
    eligible = coverage[
        coverage["observations"] >= MIN_OBSERVATIONS
    ]

    if eligible.empty:
        raise ValueError(
            "No crop-mandi combination meets MIN_OBSERVATIONS. "
            "Reduce the threshold after inspecting coverage."
        )

    best = eligible.iloc[0]

    print("\nAutomatically selected combination:")
    print(best)

    selected = df[
        (df["commodity"] == best["commodity"]) &
        (df["district"] == best["district"]) &
        (df["market"] == best["market"])
    ].copy()

if selected.empty:
    raise ValueError("Selected crop-mandi combination has no records.")

# One representative modal price per crop-mandi-date.
# Median handles multiple records on the same date.
series = (
    selected.groupby("arrival_date")["modal_price"]
    .median()
    .sort_index()
    .to_frame()
)

series.index.name = "arrival_date"
series = series.rename(columns={"modal_price": "modal_price"})

print("\n========== SELECTED SERIES ==========")
print("Observations:", len(series))
print("First date:", series.index.min())
print("Last date:", series.index.max())
print("Unique date intervals:")
print(series.index.to_series().diff().value_counts().head(10))

series.to_csv(
    OUTPUT_DIR / "selected_crop_market_series.csv"
)


# --------------------------------------------------
# 9. PRICE TREND
# --------------------------------------------------

plt.figure(figsize=(14, 5))
plt.plot(series.index, series["modal_price"])
plt.title("Historical Modal Price")
plt.xlabel("Arrival Date")
plt.ylabel("Modal Price")
plt.grid(True)
plt.tight_layout()
plt.savefig(OUTPUT_DIR / "price_trend.png")
plt.show()


# --------------------------------------------------
# 10. PRICE DISTRIBUTION
# --------------------------------------------------

plt.figure(figsize=(8, 5))
plt.hist(series["modal_price"], bins=30)
plt.title("Modal Price Distribution")
plt.xlabel("Modal Price")
plt.ylabel("Frequency")
plt.tight_layout()
plt.savefig(OUTPUT_DIR / "price_distribution.png")
plt.show()


# --------------------------------------------------
# 11. ROLLING AVERAGE
# --------------------------------------------------

series["rolling_mean_7"] = (
    series["modal_price"].rolling(window=7).mean()
)

plt.figure(figsize=(14, 5))
plt.plot(
    series.index, series["modal_price"],
    label="Original price"
)
plt.plot(
    series.index, series["rolling_mean_7"],
    label="7-observation rolling mean"
)
plt.title("Modal Price and Rolling Mean")
plt.xlabel("Arrival Date")
plt.ylabel("Modal Price")
plt.legend()
plt.grid(True)
plt.tight_layout()
plt.savefig(OUTPUT_DIR / "rolling_average.png")
plt.show()


# --------------------------------------------------
# 12. STATIONARITY TEST (ADF)
# --------------------------------------------------

def run_adf(data, label):
    data = data.dropna()

    print(f"\nADF Test: {label}")

    if len(data) < 20:
        print("Not enough observations for a useful ADF test.")
        return

    result = adfuller(data)

    print("ADF Statistic:", result[0])
    print("p-value:", result[1])

    if result[1] <= 0.05:
        print("Result: Stationary")
    else:
        print("Result: Non-stationary")

run_adf(series["modal_price"], "Original Series")

series["first_difference"] = series["modal_price"].diff()

run_adf(series["first_difference"], "First Differenced Series")


# --------------------------------------------------
# 13. ACF AND PACF
# --------------------------------------------------

price_data = series["modal_price"].dropna()

if len(price_data) >= 30:
    max_lags = min(40, len(price_data) // 2 - 1)

    fig, axes = plt.subplots(2, 1, figsize=(12, 8))

    plot_acf(price_data, lags=max_lags, ax=axes[0])
    axes[0].set_title("ACF - Original Series")

    plot_pacf(
        price_data,
        lags=max_lags,
        ax=axes[1],
        method="ywm"
    )
    axes[1].set_title("PACF - Original Series")

    plt.tight_layout()
    plt.savefig(OUTPUT_DIR / "acf_pacf.png")
    plt.show()


# --------------------------------------------------
# 14. SAVE CLEANED DATA
# --------------------------------------------------

df.to_csv(
    OUTPUT_DIR / "cleaned_real_mandi_data.csv",
    index=False
)

print("\n========== EDA COMPLETED ==========")
print("All output files saved in:")
print(OUTPUT_DIR)
