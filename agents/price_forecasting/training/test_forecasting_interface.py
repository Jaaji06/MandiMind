
import sys
from pathlib import Path

import numpy as np
import pandas as pd


# ============================================================
# PATHS
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parents[3]

FORECASTING_DIR = PROJECT_ROOT / "agents" / "price_forecasting"

RESULTS_DIR = FORECASTING_DIR / "results" / "multi_series"

SUMMARY_FILE = RESULTS_DIR / "multi_series_model_summary.csv"

OUTPUT_FILE = RESULTS_DIR / "forecasting_interface_test.csv"

sys.path.insert(0, str(PROJECT_ROOT))

from agents.price_forecasting.forecasting_agent import get_forecast


# ============================================================
# CONFIGURATION
# ============================================================

FORECAST_STEPS = 7

REQUIRED_SUMMARY_COLUMNS = [
    "Commodity",
    "Market",
    "Selected_Model",
]


# ============================================================
# VALIDATION HELPERS
# ============================================================

def is_finite_number(value):
    try:
        return bool(np.isfinite(float(value)))
    except (TypeError, ValueError):
        return False


def validate_response(response, expected_model):

    errors = []

    if response.get("status") != "success":
        errors.append("Agent status is not success.")

    if response.get("agent") != "Price Forecasting Agent":
        errors.append("Incorrect agent identification.")

    actual_model = response.get("selected_model")

    if str(actual_model).lower() != str(expected_model).lower():
        errors.append(
            f"Model mismatch: expected {expected_model}, "
            f"received {actual_model}."
        )

    if response.get("forecast_horizon_observations") != FORECAST_STEPS:
        errors.append("Incorrect forecast horizon.")

    if not is_finite_number(response.get("last_observed_price")):
        errors.append("Invalid last observed price.")
    elif float(response["last_observed_price"]) <= 0:
        errors.append("Last observed price is not positive.")

    if not isinstance(response.get("latest_historical_date"), str):
        errors.append("Missing historical observation date.")
    else:
        try:
            pd.to_datetime(response["latest_historical_date"], errors="raise")
        except Exception:
            errors.append("Invalid historical observation date.")

    if response.get("data_status") not in ["RECENT", "STALE"]:
        errors.append("Invalid data status.")

    if not isinstance(response.get("is_actionable"), bool):
        errors.append("Actionability must be Boolean.")

    if not isinstance(response.get("warning"), (str, type(None))):
        errors.append("Invalid warning field.")

    forecasts = response.get("forecast")

    if not isinstance(forecasts, list):
        errors.append("Forecast must be a list.")
        return errors

    if len(forecasts) != FORECAST_STEPS:
        errors.append(
            f"Expected {FORECAST_STEPS} forecasts, "
            f"received {len(forecasts)}."
        )
        return errors

    forecast_dates = []

    for index, item in enumerate(forecasts, start=1):

        if item.get("forecast_step") != index:
            errors.append(
                f"Incorrect forecast step at position {index}."
            )

        price = item.get("predicted_modal_price")

        if not is_finite_number(price):
            errors.append(
                f"Invalid predicted price at step {index}."
            )
        elif float(price) < 0:
            errors.append(
                f"Negative predicted price at step {index}."
            )

        try:
            forecast_date = pd.to_datetime(
                item.get("estimated_date"),
                errors="raise"
            )
            forecast_dates.append(forecast_date)
        except Exception:
            errors.append(
                f"Invalid forecast date at step {index}."
            )

        if not isinstance(item.get("date_is_estimated"), bool):
            errors.append(
                f"Invalid date-estimated flag at step {index}."
            )

    if len(forecast_dates) == FORECAST_STEPS:

        for previous, current in zip(
            forecast_dates,
            forecast_dates[1:]
        ):
            if current <= previous:
                errors.append(
                    "Forecast dates are not strictly increasing."
                )
                break

    # Verify that actionability follows the agent's defined rule.
    expected_actionable = (
        response.get("data_status") == "RECENT"
        and response.get("forecast_bridged_sessions", 0) <= 2
    )

    if response.get("is_actionable") != expected_actionable:
        errors.append("Actionability rule mismatch.")

    return errors


# ============================================================
# MAIN TEST
# ============================================================

def main():

    print("\n============================================")
    print(" MANDIMIND FORECASTING INTERFACE TEST")
    print("============================================")

    if not SUMMARY_FILE.exists():
        raise FileNotFoundError(
            f"Active model summary not found: {SUMMARY_FILE}"
        )

    summary = pd.read_csv(SUMMARY_FILE)

    missing = [
        column for column in REQUIRED_SUMMARY_COLUMNS
        if column not in summary.columns
    ]

    if missing:
        raise ValueError(
            f"Summary missing columns: {missing}"
        )

    summary = summary.dropna(
        subset=REQUIRED_SUMMARY_COLUMNS
    ).copy()

    summary["Commodity"] = summary["Commodity"].astype(str).str.strip()
    summary["Market"] = summary["Market"].astype(str).str.strip()
    summary["Selected_Model"] = (
        summary["Selected_Model"].astype(str).str.strip()
    )

    duplicate_rows = summary.duplicated(
        subset=["Commodity", "Market"],
        keep=False
    )

    if duplicate_rows.any():
        raise ValueError(
            "Duplicate active crop-market combinations found:\n"
            + summary.loc[
                duplicate_rows,
                ["Commodity", "Market"]
            ].to_string(index=False)
        )

    print("Active selected series:", len(summary))
    print("Forecast horizon:", FORECAST_STEPS, "observations")

    results = []

    for index, (_, series) in enumerate(
        summary.iterrows(),
        start=1
    ):

        commodity = series["Commodity"]
        market = series["Market"]
        expected_model = series["Selected_Model"]

        print("\n--------------------------------------------")
        print(
            f"[{index}/{len(summary)}] "
            f"{commodity} - {market}"
        )

        row = {
            "Commodity": commodity,
            "Market": market,
            "Expected_Model": expected_model,
            "Actual_Model": None,
            "Forecast_Count": 0,
            "Data_Status": None,
            "Is_Actionable": None,
            "Data_Staleness_Days": None,
            "Calendar_Status": None,
            "Status": "FAILED",
            "Error": "",
        }

        try:

            response = get_forecast(
                commodity=commodity,
                market=market,
                steps=FORECAST_STEPS
            )

            row["Actual_Model"] = response.get("selected_model")
            row["Forecast_Count"] = len(
                response.get("forecast", [])
            )
            row["Data_Status"] = response.get("data_status")
            row["Is_Actionable"] = response.get("is_actionable")
            row["Data_Staleness_Days"] = response.get(
                "data_staleness_days"
            )
            row["Calendar_Status"] = response.get("calendar_status")

            errors = validate_response(
                response,
                expected_model
            )

            if errors:
                raise ValueError(" | ".join(errors))

            row["Status"] = "PASS"

            print(
                f"Model: {row['Actual_Model']} | "
                f"Forecasts: {row['Forecast_Count']} | "
                f"Data: {row['Data_Status']} | "
                f"Actionable: {row['Is_Actionable']}"
            )

            if response.get("warning"):
                print("Warning:", response["warning"])

        except Exception as error:

            row["Error"] = str(error)

            print("FAILED:", error)

        results.append(row)

    # ========================================================
    # SAVE REPORT
    # ========================================================

    RESULTS_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    report = pd.DataFrame(results)

    report.to_csv(
        OUTPUT_FILE,
        index=False
    )

    passed = int(
        (report["Status"] == "PASS").sum()
    )

    failed = len(report) - passed

    stale = int(
        (report["Data_Status"] == "STALE").sum()
    )

    recent = int(
        (report["Data_Status"] == "RECENT").sum()
    )

    actionable = int(
        (report["Is_Actionable"] == True).sum()
    )

    non_actionable = int(
        (report["Is_Actionable"] == False).sum()
    )

    print("\n============================================")
    print(" FINAL FORECASTING INTERFACE SUMMARY")
    print("============================================")

    print("Active series:", len(report))
    print("Passed:", passed)
    print("Failed:", failed)

    print("\nDATA QUALITY SUMMARY")
    print("Recent series:", recent)
    print("Stale series:", stale)

    print("\nACTIONABILITY SUMMARY")
    print("Actionable:", actionable)
    print("Non-actionable:", non_actionable)

    print("\nReport saved:", OUTPUT_FILE)

    if failed == 0:
        print("\nALL ACTIVE FORECASTING INTERFACE TESTS PASSED.")
    else:
        print(
            f"\n{failed} ACTIVE SERIES REQUIRE INVESTIGATION."
        )


if __name__ == "__main__":
    main()
