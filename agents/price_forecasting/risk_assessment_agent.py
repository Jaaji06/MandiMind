
import argparse
import json
import re
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

try:
    from .forecast_calendar_adapter import (
        active_market,
        get_master_market_name,
        count_expected_sessions_between,
        count_expected_sessions_since,
        get_calendar_status,
    )
except ImportError:
    from forecast_calendar_adapter import (
        active_market,
        get_master_market_name,
        count_expected_sessions_between,
        count_expected_sessions_since,
        get_calendar_status,
    )


# ============================================================
# PATHS AND CONFIGURATION
# ============================================================

BASE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BASE_DIR.parents[1]

MASTER_DATA = (
    PROJECT_ROOT
    / "market_intelligence"
    / "data"
    / "combined_mandi_master.csv"
)

RESULTS_DIR = BASE_DIR / "results"
RISK_OUTPUT_DIR = RESULTS_DIR / "risk_assessment"

HOLDOUT_FILES = [
    RESULTS_DIR / "multi_series" / "multi_series_holdout_predictions.csv",
    RESULTS_DIR / "multi_series" / "multi_series_model_summary.csv",
]

TODAY = pd.Timestamp.today().normalize()


# ============================================================
# GENERAL HELPERS
# ============================================================


def safe_filename(value):
    """Convert crop/market names into Windows-safe filenames."""
    value = str(value).lower().strip()
    value = re.sub(r"[^a-z0-9_-]+", "_", value)
    return value.strip("_")

def normalise_name(value):
    """Normalise crop and market names for matching."""
    value = str(value).strip().lower()
    value = re.sub(r"\s+", " ", value)
    value = re.sub(r"\s+apmc$", "", value)
    return value


def normalise_column(value):
    """Convert a column name into a comparable form."""
    return re.sub(r"[^a-z0-9]", "", str(value).lower())


def find_column(columns, aliases):
    """Find a column using a list of possible names."""
    lookup = {normalise_column(c): c for c in columns}

    for alias in aliases:
        key = normalise_column(alias)
        if key in lookup:
            return lookup[key]

    return None


def safe_float(value):
    try:
        result = float(value)
        return result if np.isfinite(result) else None
    except (TypeError, ValueError):
        return None


def classify_level(value, low_limit, high_limit):
    if value is None:
        return "UNKNOWN"
    if value <= low_limit:
        return "LOW"
    if value <= high_limit:
        return "MEDIUM"
    return "HIGH"


# ============================================================
# LOAD AND CLEAN MASTER DATA
# ============================================================

def load_master_data():
    print("\n========== LOADING MASTER DATA ==========")

    if not MASTER_DATA.exists():
        raise FileNotFoundError(
            f"Master dataset not found: {MASTER_DATA}"
        )

    df = pd.read_csv(MASTER_DATA)

    commodity_col = find_column(
        df.columns, ["Commodity", "Crop"]
    )
    market_col = find_column(
        df.columns, ["Market", "Mandi"]
    )
    date_col = find_column(
        df.columns, ["Arrival_Date", "Arrival Date", "Date"]
    )
    price_col = find_column(
        df.columns, ["Modal_Price", "Modal Price", "Price"]
    )

    required = {
        "commodity": commodity_col,
        "market": market_col,
        "date": date_col,
        "price": price_col,
    }

    missing = [name for name, col in required.items() if col is None]

    if missing:
        raise ValueError(
            f"Could not identify required master-data columns: {missing}\n"
            f"Available columns: {list(df.columns)}"
        )

    df = df.rename(columns={
        commodity_col: "commodity",
        market_col: "market",
        date_col: "date",
        price_col: "price",
    })

    df["commodity"] = df["commodity"].astype(str).str.strip()
    df["market"] = df["market"].astype(str).str.strip()
    # Master CSV dates are dd/mm/yyyy; parse explicitly day-first.
    df["date"] = pd.to_datetime(
        df["date"], format="mixed", dayfirst=True, errors="coerce"
    )
    df["price"] = pd.to_numeric(df["price"], errors="coerce")

    df = df.dropna(
        subset=["commodity", "market", "date", "price"]
    )

    df = df[
        (df["price"] > 0)
        & (df["date"].dt.normalize() <= TODAY)
    ].copy()

    df["commodity_key"] = df["commodity"].apply(normalise_name)
    df["market_key"] = df["market"].apply(normalise_name)

    # One price per crop-market-date.
    df = (
        df.groupby(
            ["commodity_key", "market_key", "date"],
            as_index=False
        )
        .agg({
            "commodity": "first",
            "market": "first",
            "price": "median",
        })
        .sort_values("date")
    )

    print(f"Clean observations: {len(df)}")
    print(
        "Latest dataset date:",
        df["date"].max().strftime("%Y-%m-%d")
    )

    return df


# ============================================================
# PRICE VOLATILITY
# ============================================================

def calculate_volatility(series):
    prices = series["price"].astype(float).to_numpy()
    dates = pd.to_datetime(series["date"]).to_numpy()

    mean_price = float(np.mean(prices))
    std_price = float(np.std(prices, ddof=1)) if len(prices) > 1 else 0

    cv = std_price / mean_price if mean_price else 0

    daily_returns = []

    for i in range(1, len(prices)):
        elapsed_days = (
            pd.Timestamp(dates[i]) - pd.Timestamp(dates[i - 1])
        ).days

        if elapsed_days <= 0 or prices[i - 1] <= 0:
            continue

        daily_return = abs(
            np.log(prices[i] / prices[i - 1])
        ) / elapsed_days

        daily_returns.append(daily_return)

    p90_daily_return = (
        float(np.percentile(daily_returns, 90))
        if daily_returns else 0
    )

    if cv >= 0.30 or p90_daily_return >= 0.10:
        level = "HIGH"
    elif cv >= 0.15 or p90_daily_return >= 0.05:
        level = "MEDIUM"
    else:
        level = "LOW"

    return {
        "mean_price": round(mean_price, 2),
        "standard_deviation": round(std_price, 2),
        "coefficient_of_variation": round(cv, 4),
        "p90_daily_absolute_log_return": round(
            p90_daily_return, 4
        ),
        "volatility_level": level,
    }


# ============================================================
# PRICE TREND
# ============================================================

def calculate_trend(series):
    prices = series["price"].astype(float).tolist()

    if len(prices) < 10:
        return {
            "trend": "INSUFFICIENT_DATA",
            "percentage_change": None,
        }

    recent = prices[-30:]
    previous = prices[-60:-30]

    if not previous:
        return {
            "trend": "INSUFFICIENT_DATA",
            "percentage_change": None,
        }

    recent_median = float(np.median(recent))
    previous_median = float(np.median(previous))

    if previous_median == 0:
        percentage_change = 0
    else:
        percentage_change = (
            (recent_median - previous_median)
            / previous_median
        ) * 100

    if percentage_change >= 10:
        trend = "INCREASING"
    elif percentage_change <= -10:
        trend = "DECREASING"
    else:
        trend = "STABLE"

    return {
        "trend": trend,
        "recent_median_price": round(recent_median, 2),
        "previous_median_price": round(previous_median, 2),
        "percentage_change": round(percentage_change, 2),
    }


# ============================================================
# DATA RELIABILITY
# ============================================================

def calculate_data_reliability(series, market, as_of=None):
    today = TODAY if as_of is None else pd.Timestamp(as_of).normalize()
    dates = pd.to_datetime(series["date"]).sort_values().reset_index(drop=True)
    ordered = series.sort_values("date").reset_index(drop=True)
    prices = ordered["price"].astype(float)

    gaps = dates.diff().dt.days.dropna()
    one_day_percentage = (
        float((gaps == 1).mean() * 100) if len(gaps) else 0
    )

    unchanged = (
        float((prices.diff().dropna() == 0).mean() * 100)
        if len(prices) > 1 else 0
    )

    longest_repeat = 1
    current_repeat = 1
    price_values = prices.tolist()

    for i in range(1, len(price_values)):
        if price_values[i] == price_values[i - 1]:
            current_repeat += 1
            longest_repeat = max(longest_repeat, current_repeat)
        else:
            current_repeat = 1

    changes = prices.pct_change().replace(
        [np.inf, -np.inf], np.nan
    ).dropna() * 100

    max_abs_change = (
        float(changes.abs().max()) if len(changes) else 0
    )
    extreme_change_count = int((changes.abs() > 100).sum())

    latest_date = dates.max().normalize()
    staleness_days = int((today - latest_date).days)
    max_gap_days = int(gaps.max()) if len(gaps) else 0

    date_values = dates.dt.date.tolist()
    expected_gap_sessions = [
        count_expected_sessions_between(
            market,
            date_values[index - 1],
            date_values[index],
        )
        for index in range(1, len(date_values))
    ]

    max_expected_gap_sessions = (
        max(expected_gap_sessions) if expected_gap_sessions else 0
    )
    complete_session_percentage = (
        float(
            sum(value == 0 for value in expected_gap_sessions)
            / len(expected_gap_sessions) * 100
        )
        if expected_gap_sessions else 100.0
    )

    expected_sessions_stale = count_expected_sessions_since(
        market,
        latest_date,
        as_of=today.date(),
    )
    calendar_status = get_calendar_status(market)

    flags = []
    severe_flags = []

    def add_flag(message, severe=False):
        flags.append(message)
        if severe:
            severe_flags.append(message)

    if expected_sessions_stale > 3:
        add_flag(
            "Several expected selling sessions have passed without new data.",
            expected_sessions_stale > 7,
        )
    elif staleness_days > 14:
        add_flag(
            "Historical data is old in calendar time.",
            staleness_days > 30,
        )

    if max_expected_gap_sessions > 20:
        add_flag(
            "Long gaps exist across expected mandi selling sessions.",
            max_expected_gap_sessions > 60,
        )

    if complete_session_percentage < 50:
        add_flag(
            "Low coverage of configured open selling sessions.",
            complete_session_percentage < 30,
        )

    if unchanged > 80:
        add_flag(
            "Very high proportion of unchanged consecutive prices.",
            unchanged > 90,
        )

    if max_abs_change > 500:
        add_flag(
            "Extreme percentage price changes require source verification.",
            max_abs_change > 1000,
        )

    if len(severe_flags) >= 2:
        reliability = "POOR"
    elif severe_flags or len(flags) >= 2:
        reliability = "MODERATE"
    else:
        reliability = "GOOD"

    return {
        "latest_observation_date": latest_date.strftime("%Y-%m-%d"),
        "data_staleness_days": staleness_days,
        "expected_trade_sessions_since_latest": expected_sessions_stale,
        "maximum_observation_gap_days": max_gap_days,
        "maximum_expected_trade_session_gap": max_expected_gap_sessions,
        "one_day_interval_percentage": round(one_day_percentage, 2),
        "complete_trade_session_interval_percentage": round(
            complete_session_percentage, 2
        ),
        "unchanged_price_percentage": round(unchanged, 2),
        "longest_repeated_price_run": longest_repeat,
        "maximum_absolute_price_change_percentage": round(
            max_abs_change, 2
        ),
        "price_changes_over_100_percent": extreme_change_count,
        "calendar_status": calendar_status,
        "reliability_level": reliability,
        "warning_flags": flags,
    }


# HOLDOUT FORECAST RELIABILITY
# Supports long-format and wide-format CSVs.
# ============================================================

def calculate_metrics(actual, predicted):
    actual = np.asarray(actual, dtype=float)
    predicted = np.asarray(predicted, dtype=float)

    valid = (
        np.isfinite(actual)
        & np.isfinite(predicted)
        & (actual > 0)
    )

    actual = actual[valid]
    predicted = predicted[valid]

    if len(actual) == 0:
        return None

    errors = predicted - actual

    return {
        "observations": int(len(actual)),
        "mae": round(float(np.mean(np.abs(errors))), 4),
        "rmse": round(float(np.sqrt(np.mean(errors ** 2))), 4),
        "mape": round(
            float(np.mean(np.abs(errors / actual)) * 100), 4
        ),
    }


def compare_model(selected, mae, baseline):
    if selected == "Naive":
        return "BASELINE_ONLY", None
    if baseline is None or not np.isfinite([baseline, mae]).all():
        return "UNKNOWN", None
    if baseline == 0:
        return ("POOR" if mae > 0 else "MODERATE"), None
    gain = 100 * (baseline - mae) / baseline
    return ("GOOD" if gain >= 5 else "MODERATE" if gain >= -5 else "POOR"), round(gain, 2)


def load_holdout_reliability(commodity, market):
    """
    Read independent holdout predictions and compare model errors.
    Returns UNKNOWN if the available file schema cannot be interpreted.
    """

    if __package__:
        from .predict_multi_series import find_series_metadata
    else:
        from predict_multi_series import find_series_metadata
    market = active_market(commodity, market)
    try:
        selected = find_series_metadata(commodity, market)[0]["selected_model"]
    except (ValueError, KeyError):
        return {"status": "NO_MODEL", "reliability_level": "UNKNOWN"}
    file_path = next(
        (path for path in HOLDOUT_FILES if path.exists()),
        None
    )

    if file_path is None:
        return {
            "status": "UNAVAILABLE",
            "reliability_level": "UNKNOWN",
            "warning": "No multi-series holdout result file was found.",
        }

    try:
        df = pd.read_csv(file_path)
    except Exception as exc:
        return {
            "status": "ERROR",
            "reliability_level": "UNKNOWN",
            "warning": f"Could not read holdout file: {exc}",
        }

    print(f"\nHoldout evaluation file: {file_path.name}")

    commodity_col = find_column(
        df.columns, ["Commodity", "Crop"]
    )
    market_col = find_column(
        df.columns, ["Market", "Mandi"]
    )

    if commodity_col is None or market_col is None:
        return {
            "status": "UNRECOGNISED_SCHEMA",
            "reliability_level": "UNKNOWN",
            "available_columns": list(df.columns),
            "warning": (
                "Could not identify crop and market columns "
                "in the holdout file."
            ),
        }

    df["commodity_key"] = df[commodity_col].apply(normalise_name)
    df["market_key"] = df[market_col].apply(normalise_name)

    crop_key = normalise_name(commodity)
    market_key = normalise_name(market)

    df = df[
        (df["commodity_key"] == crop_key)
        & (df["market_key"] == market_key)
    ].copy()

    if df.empty:
        return {
            "status": "NO_SERIES_MATCH",
            "reliability_level": "UNKNOWN",
            "warning": (
                "No holdout evaluation rows found for this crop-market."
            ),
        }

    # Common actual and prediction column names.
    actual_col = find_column(
        df.columns,
        ["Actual", "Actual_Price", "Actual_Value", "y_true"]
    )

    prediction_col = find_column(
        df.columns,
        ["Prediction", "Predicted", "Predicted_Price",
         "Forecast", "y_pred"]
    )

    model_col = find_column(
        df.columns,
        ["Model", "Model_Name", "Algorithm"]
    )

    # Case A: long format:
    # Commodity, Market, Model, Actual, Prediction
    if actual_col and prediction_col and model_col:
        results = {}

        for model_name, group in df.groupby(model_col):
            metrics = calculate_metrics(
                pd.to_numeric(group[actual_col], errors="coerce"),
                pd.to_numeric(group[prediction_col], errors="coerce"),
            )
            if metrics:
                results[str(model_name)] = metrics

    else:
        # Case B: wide format:
        # Commodity, Market, Actual, XGBoost_Prediction,
        # Naive_Prediction, etc.
        if actual_col is None:
            return {
                "status": "UNRECOGNISED_SCHEMA",
                "reliability_level": "UNKNOWN",
                "available_columns": list(df.columns),
                "warning": (
                    "Could not identify actual price column "
                    "in the holdout file."
                ),
            }

        results = {}

        actual_values = pd.to_numeric(
            df[actual_col], errors="coerce"
        )

        for column in df.columns:
            name = normalise_column(column)

            if (
                column == actual_col
                or "prediction" not in name
                and "forecast" not in name
            ):
                continue

            model_name = re.sub(
                r"prediction|forecast|price",
                "",
                str(column),
                flags=re.IGNORECASE
            ).strip("_ -")

            metrics = calculate_metrics(
                actual_values,
                pd.to_numeric(df[column], errors="coerce")
            )

            if metrics:
                results[model_name or str(column)] = metrics

    if not results:
        return {
            "status": "NO_METRICS",
            "reliability_level": "UNKNOWN",
            "available_columns": list(df.columns),
            "warning": "No usable prediction columns were found.",
        }

    # Identify a Naive baseline if available.
    naive_name = next(
        (
            name for name in results
            if "naive" in name.lower()
        ),
        None
    )

    # Best model by MAE.
    best_name = min(
        results,
        key=lambda name: results[name]["mae"]
    )

    best_metrics = results[best_name]
    if selected not in results:
        return {"status": "NO_SELECTED_METRICS", "evaluated_model": selected,
                "model_metrics": results, "reliability_level": "UNKNOWN"}
    metrics = results[selected]
    reliability, comparison = compare_model(selected, metrics["mae"], results.get(naive_name, {}).get("mae"))

    return {
        "status": "AVAILABLE",
        "evaluation_file": file_path.name,
        "evaluated_model": selected,
        "evaluated_metrics": metrics,
        "holdout_observations": metrics["observations"],
        "model_metrics": results,
        "best_model_by_mae": best_name,
        "best_model_mae": best_metrics["mae"],
        "best_model_rmse": best_metrics["rmse"],
        "best_model_mape": best_metrics["mape"],
        "naive_baseline_model": naive_name,
        "mae_improvement_over_naive_percentage": comparison,
        "reliability_level": reliability,
        "interpretation": (
            "Selected model outperforms the Naive baseline."
            if reliability == "GOOD"
            else "Model performance is close to the Naive baseline."
            if reliability == "MODERATE"
            else "The deployed model is the Naive baseline."
            if reliability == "BASELINE_ONLY"
            else "Forecast model does not outperform the Naive baseline."
            if reliability == "POOR"
            else "Model comparison could not be established."
        ),
    }


# ============================================================
# OVERALL RISK
# ============================================================

LEVEL_SCORE = {
    "LOW": 1,
    "GOOD": 1,
    "BASELINE_ONLY": 2,
    "MEDIUM": 2,
    "MODERATE": 2,
    "HIGH": 3,
    "POOR": 3,
    "UNKNOWN": 0,
    "INSUFFICIENT_DATA": 0,
}


def get_risk_level(price_risk, data_risk, forecast_risk):
    scores = [
        LEVEL_SCORE.get(price_risk, 0),
        LEVEL_SCORE.get(data_risk, 0),
        LEVEL_SCORE.get(forecast_risk, 0),
    ]

    if not all(scores):
        return "UNKNOWN"
    maximum = max(scores)

    if maximum >= 3:
        return "HIGH"
    if maximum == 2:
        return "MEDIUM"
    return "LOW"


# ============================================================
# MAIN AGENT FUNCTION
# ============================================================

def weighted_candidate(price, data, forecast, volatility):
    """Experimental policy. Never determines forecast eligibility."""
    p, d, f = (LEVEL_SCORE.get(x, 0) for x in (price, data, forecast))
    if not all((p, d, f)):
        return "UNKNOWN"
    if (volatility["coefficient_of_variation"] >= .6 or
            volatility["p90_daily_absolute_log_return"] >= .2 or d == 3 or f == 3):
        return "HIGH"
    score = 40 * p + 25 * d + 35 * f
    return "HIGH" if score >= 250 else "MEDIUM" if score >= 150 else "LOW"


def get_risk_assessment(commodity, market):
    market = active_market(commodity, market)
    master = load_master_data()

    crop_key = normalise_name(commodity)
    market_key = normalise_name(
        get_master_market_name(market)
    )

    series = master[
        (master["commodity_key"] == crop_key)
        & (master["market_key"] == market_key)
    ].sort_values("date").copy()

    if series.empty:
        raise ValueError(
            f"No data found for {commodity} - {market}"
        )

    print("\nCROP:", commodity)
    print("MARKET:", market)
    print("OBSERVATIONS:", len(series))
    print("FIRST DATE:", series["date"].min().strftime("%Y-%m-%d"))
    print("LATEST DATE:", series["date"].max().strftime("%Y-%m-%d"))

    # Rolling window selected by training/backtest_risk.py, using observation counts.
    volatility = calculate_volatility(series.tail(60))
    volatility["observations_used"] = min(60, len(series))
    trend = calculate_trend(series)
    data_quality = calculate_data_reliability(series, market)

    forecast = load_holdout_reliability(commodity, market)

    # Price risk combines volatility and trend severity.
    trend_risk = (
        "MEDIUM"
        if trend["trend"] in ["INCREASING", "DECREASING"]
        else "LOW"
    )

    price_risk = max(
        [volatility["volatility_level"], trend_risk],
        key=lambda level: LEVEL_SCORE[level]
    )

    data_risk = (
        "HIGH" if data_quality["reliability_level"] == "POOR"
        else "MEDIUM" if data_quality["reliability_level"] == "MODERATE"
        else "LOW"
    )

    forecast_risk = forecast.get("reliability_level", "UNKNOWN")

    overall_risk = get_risk_level(
        price_risk, data_risk, forecast_risk
    )

    warnings_list = list(data_quality["warning_flags"])

    if data_quality.get("calendar_status") != "VERIFIED":
        warnings_list.append(
            "Mandi operating calendar is provisional; "
            "session-based freshness and gap metrics are estimates."
        )

    if forecast_risk == "POOR":
        warnings_list.append(
            "Forecast model performs worse than the Naive baseline."
        )
    elif forecast_risk == "BASELINE_ONLY":
        warnings_list.append(
            "The deployed model is the Naive baseline."
        )
    elif forecast_risk == "UNKNOWN":
        warnings_list.append(
            "Forecast reliability could not be established."
        )

    if data_risk == "HIGH":
        warnings_list.append(
            "Poor data reliability reduces confidence in the assessment."
        )

    result = {
        "status": "SUCCESS",
        "agent": "Risk Assessment Agent",
        "commodity": commodity,
        "market": market,
        "generated_on": TODAY.strftime("%Y-%m-%d"),
        "observation_count": int(len(series)),
        "price_risk": price_risk,
        "data_risk": data_risk,
        "forecast_risk": forecast_risk,
        "overall_risk": overall_risk,
        "volatility": volatility,
        "historical_volatility": calculate_volatility(series),
        "risk_policy": "max_60",
        "trend": trend,
        "data_reliability": data_quality,
        "forecast_reliability": forecast,
        "warning_flags": warnings_list,
        "disclaimer": (
            "This is a rule-based decision-support assessment, "
            "not a guarantee of future market prices. Holdout "
            "metrics describe historical test performance and "
            "do not guarantee future forecast accuracy. "
            "Price units and the provisional mandi operating calendar "
            "must be independently verified. Session-based data quality "
            "metrics are estimates until the calendar is confirmed."
        ),
    }

        # Save JSON response.
    RISK_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    safe_commodity = safe_filename(crop_key)
    safe_market = safe_filename(market_key)
    filename = f"{safe_commodity}__{safe_market}__risk.json"
    output_path = RISK_OUTPUT_DIR / filename


    with open(output_path, "w", encoding="utf-8") as file:
        json.dump(result, file, indent=4, ensure_ascii=False)

    print("\n========== RISK SUMMARY ==========")
    print("Price risk:", price_risk)
    print("Data risk:", data_risk)
    print("Forecast risk:", forecast_risk)
    print("Overall risk:", overall_risk)
    print("Volatility:", volatility["volatility_level"])
    print("Trend:", trend["trend"])
    print("Data reliability:", data_quality["reliability_level"])

    print("\n========== FORECAST RELIABILITY ==========")

    print("Status:", forecast.get("status"))

    print("\nMODEL-WISE HOLDOUT COMPARISON:")

    model_metrics = forecast.get("model_metrics", {})

    if model_metrics:
        for model_name, metrics in model_metrics.items():
            print(f"\n{model_name}")
            print("  Observations:", metrics.get("observations"))
            print("  MAE:", metrics.get("mae"))
            print("  RMSE:", metrics.get("rmse"))
            print("  MAPE:", metrics.get("mape"))
    else:
        print("Model-wise metrics unavailable.")

    print("EVALUATED MODEL:", forecast.get("evaluated_model", "Unknown"))
    print("\nBEST MODEL:", forecast.get("best_model_by_mae", "Unknown"))
    print("BEST MODEL MAE:", forecast.get("best_model_mae", "Unknown"))
    print("BEST MODEL RMSE:", forecast.get("best_model_rmse", "Unknown"))
    print("BEST MODEL MAPE:", forecast.get("best_model_mape", "Unknown"))

    print(
        "MAE IMPROVEMENT OVER NAIVE (%):",
        forecast.get("mae_improvement_over_naive_percentage", "Unknown")
    )

    print("FORECAST RELIABILITY:", forecast.get("reliability_level"))
    print("INTERPRETATION:", forecast.get("interpretation", "Unavailable"))

    print("\n========== WARNING FLAGS ==========")
    if warnings_list:
        for warning in warnings_list:
            print("-", warning)
    else:
        print("No major warning flags.")

    print("\nSaved risk assessment:", output_path)

    return result


# ============================================================
# COMMAND LINE
# ============================================================

def main():
    parser = argparse.ArgumentParser(
        description="MandiMind Risk Assessment Agent"
    )

    parser.add_argument(
        "--commodity",
        required=True,
        help="Crop name, e.g. Tomato"
    )

    parser.add_argument(
        "--market",
        required=True,
        help="Market name, e.g. Kolar"
    )

    args = parser.parse_args()

    print("\n============================================")
    print("       MANDIMIND RISK ASSESSMENT AGENT")
    print("============================================")

    get_risk_assessment(args.commodity, args.market)

    print("\n========== RISK ASSESSMENT COMPLETED ==========")


if __name__ == "__main__":
    main()
