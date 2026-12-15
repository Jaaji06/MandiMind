
import argparse
import json
import re
from pathlib import Path
from datetime import datetime

import hashlib
import numpy as np
import pandas as pd

try:
    from .forecast_calendar_adapter import (
        active_market,
        get_master_market_name,
        get_next_open_selling_dates,
        count_expected_sessions_since,
        get_calendar_status,
    )
except ImportError:
    from forecast_calendar_adapter import (
        active_market,
        get_master_market_name,
        get_next_open_selling_dates,
        count_expected_sessions_since,
        get_calendar_status,
    )


# ============================================================
# PATHS AND CONFIGURATION
# ============================================================

BASE_DIR = Path(__file__).resolve().parent
PROJECT_DIR = BASE_DIR.parent.parent

MASTER_DATA = (
    PROJECT_DIR
    / "market_intelligence"
    / "data"
    / "combined_mandi_master.csv"
)

MODEL_DIR = BASE_DIR / "models" / "multi_series"

RESULT_DIR = BASE_DIR / "results" / "predictions"
RESULT_DIR.mkdir(parents=True, exist_ok=True)

FEATURES = [
    "lag_1",
    "lag_2",
    "lag_3",
    "lag_7",
    "lag_14",
    "rolling_mean_7",
    "rolling_mean_14",
    "rolling_std_7",
    "rolling_std_14",
    "pct_change_1",
    "pct_change_7",
    "day_of_week",
    "month",
]

MIN_HISTORY = 14


# ============================================================
# NORMALIZATION HELPERS
# ============================================================

def safe_name(value):

    value = str(value).lower().strip()

    value = re.sub(
        r"[^a-z0-9]+",
        "_",
        value
    )

    return value.strip("_")


def normalize_market(value):

    value = str(value).strip()

    value = re.sub(
        r"\s+APMC$",
        "",
        value,
        flags=re.IGNORECASE
    )

    return value.strip().lower()


def normalize_commodity(value):

    return str(value).strip().lower()


# ============================================================
# LOAD AND PREPARE HISTORICAL DATA
# ============================================================

def load_historical_data():

    print("\n========== LOADING HISTORICAL DATA ==========")

    if not MASTER_DATA.exists():

        raise FileNotFoundError(
            f"Master dataset not found: {MASTER_DATA}"
        )

    df = pd.read_csv(MASTER_DATA)

    required_columns = [
        "Commodity",
        "Market",
        "Arrival_Date",
        "Modal_Price",
    ]

    missing = [
        col for col in required_columns
        if col not in df.columns
    ]

    if missing:

        raise ValueError(
            f"Missing required columns: {missing}"
        )

    # Master CSV dates are dd/mm/yyyy; dayfirst prevents silent month/day swaps.
    df["Arrival_Date"] = pd.to_datetime(
        df["Arrival_Date"],
        format="mixed",
        dayfirst=True,
        errors="coerce"
    )

    df["Modal_Price"] = pd.to_numeric(
        df["Modal_Price"],
        errors="coerce"
    )

    df = df.dropna(
        subset=[
            "Commodity",
            "Market",
            "Arrival_Date",
            "Modal_Price",
        ]
    )

    # Exclude future-dated observations.
    today = pd.Timestamp.today().normalize()

    df = df[df["Arrival_Date"] <= today]

    # Only positive modal prices are usable.
    df = df[df["Modal_Price"] > 0].copy()

    df["commodity_key"] = (
        df["Commodity"].apply(normalize_commodity)
    )

    df["market_key"] = (
        df["Market"].apply(normalize_market)
    )

    # One observation per crop-market-date.
    df = (
        df.groupby(
            [
                "commodity_key",
                "market_key",
                "Arrival_Date",
            ],
            as_index=False
        )["Modal_Price"]
        .median()
    )

    print("Usable observations:", len(df))

    print(
        "Latest available date:",
        df["Arrival_Date"].max().date()
    )

    return df


# ============================================================
# LOAD MODEL METADATA
# ============================================================

def find_series_metadata(commodity, market):

    metadata_files = list(
        MODEL_DIR.glob("*_metadata.json")
    )

    target_commodity = normalize_commodity(commodity)
    target_market = normalize_market(market)

    for metadata_file in metadata_files:

        with open(
            metadata_file,
            "r",
            encoding="utf-8"
        ) as file:

            metadata = json.load(file)

        saved_commodity = normalize_commodity(
            metadata.get("commodity", "")
        )

        saved_market = normalize_market(
            metadata.get("market", "")
        )

        if (
            saved_commodity == target_commodity
            and saved_market == target_market
        ):

            return metadata, metadata_file

    raise ValueError(
        f"No trained model metadata found for "
        f"{commodity} - {market}"
    )


# ============================================================
# BUILD FEATURES
# ============================================================

def build_features(history, target_date):

    history = np.asarray(
        history,
        dtype=float
    )

    if len(history) < MIN_HISTORY:

        raise ValueError(
            "At least 14 historical observations are required."
        )

    reference_1 = history[-2]

    reference_7 = history[-8]

    features = {

        "lag_1": history[-1],

        "lag_2": history[-2],

        "lag_3": history[-3],

        "lag_7": history[-7],

        "lag_14": history[-14],

        "rolling_mean_7": np.mean(
            history[-7:]
        ),

        "rolling_mean_14": np.mean(
            history[-14:]
        ),

        "rolling_std_7": np.std(
            history[-7:],
            ddof=1
        ),

        "rolling_std_14": np.std(
            history[-14:],
            ddof=1
        ),

        "pct_change_1": (
            (history[-1] - reference_1)
            / max(abs(reference_1), 1e-8)
        ) * 100,

        "pct_change_7": (
            (history[-1] - reference_7)
            / max(abs(reference_7), 1e-8)
        ) * 100,

        "day_of_week": target_date.day_of_week,

        "month": target_date.month,
    }

    return pd.DataFrame(
        [[features[name] for name in FEATURES]],
        columns=FEATURES
    )


# ============================================================
# DETERMINE APPROXIMATE FUTURE OBSERVATION DATES
# ============================================================

def estimate_observation_interval(dates):

    dates = pd.Series(
        pd.to_datetime(dates)
    ).sort_values()

    gaps = dates.diff().dt.days.dropna()

    positive_gaps = gaps[gaps > 0]

    if len(positive_gaps) == 0:

        return 1

    return max(
        1,
        int(round(positive_gaps.median()))
    )


# ============================================================
# GENERATE FORECAST
# ============================================================

def generate_forecast(
    commodity,
    market,
    steps=7
):

    print("\n============================================")
    print("       MANDIMIND FORECASTING AGENT")
    print("============================================")

    if steps < 1:

        raise ValueError(
            "Forecast steps must be at least 1."
        )

    market = active_market(commodity, market)
    # 1. Load historical data.
    df = load_historical_data()

    # 2. Find the requested crop-market combination.
    crop_key = normalize_commodity(commodity)

    # Model metadata retains the legacy market name, but the merged master
    # dataset uses Member 1's canonical APMC market names.
    master_market_key = normalize_market(
        get_master_market_name(market)
    )

    series = df[
        (df["commodity_key"] == crop_key)
        &
        (df["market_key"] == master_market_key)
    ].copy()

    if series.empty:

        raise ValueError(
            f"No historical data found for "
            f"{commodity} - {market}"
        )

    series = series.sort_values(
        "Arrival_Date"
    )

    dates = series["Arrival_Date"].reset_index(
        drop=True
    )

    prices = series["Modal_Price"].astype(
        float
    ).tolist()

    if len(prices) < MIN_HISTORY:

        raise ValueError(
            "Insufficient historical observations."
        )

    latest_date = dates.iloc[-1]

    latest_price = prices[-1]

    # Check how old the latest observation is.
    today = pd.Timestamp.today().normalize()

    data_staleness_days = (
        today - latest_date.normalize()
    ).days

    expected_sessions_stale = count_expected_sessions_since(
        market,
        latest_date,
        as_of=today.date(),
    )
    calendar_status = get_calendar_status(market)

    print("\n========== DATA FRESHNESS ==========")

    print("Today's date:", today.date())

    print("Latest observation:", latest_date.date())

    print("Data staleness:", data_staleness_days, "days")

    print(
        "Expected open sessions since latest observation:",
        expected_sessions_stale,
    )
    print("Calendar verification:", calendar_status)

    if expected_sessions_stale > 3 or data_staleness_days > 14:
        print(
            "WARNING: Historical data is stale. "
            "Do not treat this as a current market forecast."
        )
    else:
        print(
            "Historical data is recent relative to the configured "
            "mandi operating calendar."
        )
    

    print("\nCROP:", commodity)

    print("MARKET:", market)

    print("OBSERVATIONS:", len(prices))

    print("FIRST DATE:", dates.iloc[0].date())

    print("LATEST DATE:", latest_date.date())

    print("LATEST PRICE:", latest_price)

    # 3. Load metadata.
    metadata, metadata_path = find_series_metadata(
        commodity,
        market
    )

    selected_model = metadata.get(
        "selected_model"
    )

    print("\n========== MODEL INFORMATION ==========")

    print("Selected model:", selected_model)

    print(
        "Training end date:",
        metadata.get("end_date", "Not available")
    )

    # 4. Load the model only if XGBoost was selected.
    model = None

    if selected_model == "XGBoost":

        model_file = metadata.get("model_file")

        if not model_file:

            raise ValueError(
                "Model filename missing in metadata."
            )

        model_path = Path(model_file)

        # Metadata from the training run may contain an absolute Windows
        # path. Prefer it when it exists; otherwise resolve the filename
        # inside this repository's model directory.
        if not model_path.exists():
            portable_name = Path(
                str(model_file).replace("\\", "/")
            ).name
            model_path = MODEL_DIR / portable_name

        if not model_path.exists():
            raise FileNotFoundError(
                f"Saved model not found: {model_path}"
            )

        portable = MODEL_DIR / "portable"
        manifest = portable / "sources.json"
        hashes = json.loads(manifest.read_text()) if manifest.exists() else {}
        native = portable / (model_path.stem + ".ubj")
        if native.exists() and hashes.get(model_path.name) == hashlib.sha256(model_path.read_bytes()).hexdigest():
            from xgboost import XGBRegressor
            model = XGBRegressor()
            model.load_model(native)
        else:
            # A newly trained artifact takes precedence over an obsolete export.
            import joblib
            model = joblib.load(model_path)

        print("Loaded XGBoost model:", model_path.name)

    elif selected_model == "Naive":

        print(
            "Using Naive baseline: "
            "latest observed price."
        )

    else:

        raise ValueError(
            f"Unsupported selected model: {selected_model}"
        )

    # 5. Determine calendar-aligned dates and whether a short data gap
    # can be bridged safely. Long gaps remain non-actionable and are not
    # recursively forecast through.
    median_interval = estimate_observation_interval(dates)

    data_is_recent = (
        expected_sessions_stale <= 3
        and data_staleness_days <= 14
    )

    # Bridge a limited gap so a short stale interval does not produce
    # forecast dates in the past. Very long gaps are not recursively
    # projected through; those outputs remain explicitly stale.
    can_bridge_to_today = (
        expected_sessions_stale <= 30
        and data_staleness_days <= 90
    )
    bridged_sessions = (
        expected_sessions_stale if can_bridge_to_today else 0
    )

    forecast_dates = get_next_open_selling_dates(
        market_name=market,
        from_date=latest_date,
        count=bridged_sessions + steps,
    )

    print("\n========== CALENDAR ALIGNMENT ==========")
    print("Calendar status:", calendar_status)
    print("Expected sessions since last observation:", expected_sessions_stale)
    print("Sessions recursively bridged:", bridged_sessions)
    print("Forecast dates use configured mandi selling days.")
    if calendar_status != "VERIFIED":
        print(
            "WARNING: Mandi calendar is provisional; "
            "forecast dates are calendar estimates."
        )

    # 6. Recursive forecasting. When the latest data is recent, first
    # predict any missing open sessions through today, then return only
    # forecasts dated after today. For stale series, keep the forecast
    # anchored at the last observation and mark it non-actionable.
    history = prices.copy()
    forecast_rows = []
    model_step = 0

    for estimated_date in forecast_dates:
        model_step += 1

        if selected_model == "Naive":
            prediction = latest_price
        else:
            X = build_features(
                history,
                pd.Timestamp(estimated_date),
            )
            prediction = float(model.predict(X)[0])

        prediction = max(0.0, prediction)
        history.append(prediction)

        # Bridging forecasts update recursive history but are not exposed
        # as the requested future horizon.
        if (
            can_bridge_to_today
            and pd.Timestamp(estimated_date).normalize() <= today
        ):
            continue

        forecast_step = len(forecast_rows) + 1
        forecast_rows.append({
            "Commodity": commodity,
            "Market": market,
            "Forecast_Step": forecast_step,
            "Estimated_Date": pd.Timestamp(estimated_date).date(),
            "Predicted_Modal_Price": round(prediction, 2),
            "Selected_Model": selected_model,
            "Last_Observed_Price": round(latest_price, 2),
            "Latest_Historical_Date": latest_date.date(),
            "Median_Observation_Interval_Days": median_interval,
            "Date_Is_Estimated": True,
            "Forecast_Generated_On": today.date(),
            "Data_Staleness_Days": data_staleness_days,
            "Expected_Trade_Sessions_Since_Last_Observation": expected_sessions_stale,
            "Forecast_Bridged_Sessions": bridged_sessions,
            "Calendar_Status": calendar_status,
            "Forecast_Date_Basis": (
                "AFTER_TODAY"
                if can_bridge_to_today
                else "AFTER_LAST_OBSERVATION"
            ),
            "Data_Status": (
                "STALE"
                if not data_is_recent
                else "RECENT"
            ),
        })

    if len(forecast_rows) != steps:
        raise RuntimeError(
            f"Expected {steps} future forecast rows, "
            f"but generated {len(forecast_rows)}."
        )

    # 7. Convert to DataFrame.
    forecast_df = pd.DataFrame(
        forecast_rows
    )

    # 8. Save predictions.
    output_name = (
        f"{safe_name(commodity)}__"
        f"{safe_name(market)}__forecast.csv"
    )

    output_path = RESULT_DIR / output_name

    forecast_df.to_csv(
        output_path,
        index=False
    )

    print("\n========== FORECAST RESULTS ==========")

    print(
        forecast_df[
            [
                "Forecast_Step",
                "Estimated_Date",
                "Predicted_Modal_Price",
                "Selected_Model",
            ]
        ].to_string(index=False)
    )

    print("\nSaved forecast:", output_path)

    print("\n========== FORECAST COMPLETED ==========")

    return forecast_df


# ============================================================
# COMMAND LINE INTERFACE
# ============================================================

if __name__ == "__main__":

    parser = argparse.ArgumentParser(
        description="MandiMind Multi-Series Forecasting Agent"
    )

    parser.add_argument(
        "--commodity",
        required=True,
        help="Crop name"
    )

    parser.add_argument(
        "--market",
        required=True,
        help="Mandi name"
    )

    parser.add_argument(
        "--steps",
        type=int,
        default=7,
        help="Number of future observations to forecast"
    )

    args = parser.parse_args()

    generate_forecast(
        commodity=args.commodity,
        market=args.market,
        steps=args.steps
    )
