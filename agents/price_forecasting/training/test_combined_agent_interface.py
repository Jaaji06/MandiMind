
import json
import sys
from pathlib import Path

import pandas as pd

# --------------------------------------------------
# PROJECT PATHS
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[3]

METADATA_DIR = (
    PROJECT_ROOT
    / "agents"
    / "price_forecasting"
    / "models"
    / "multi_series"
)

OUTPUT_DIR = (
    PROJECT_ROOT
    / "agents"
    / "price_forecasting"
    / "results"
    / "multi_series"
)

OUTPUT_FILE = OUTPUT_DIR / "combined_agent_interface_test.csv"

sys.path.insert(0, str(PROJECT_ROOT))
from agents.price_forecasting.forecast_calendar_adapter import active_series
from agents.price_forecasting.predict_multi_series import find_series_metadata

from agents.price_forecasting.forecasting_agent import get_forecast
from agents.price_forecasting.risk_assessment_agent import get_risk_assessment


# --------------------------------------------------
# EXPECTED OUTPUT STRUCTURES
# --------------------------------------------------

FORECAST_REQUIRED_KEYS = {
    "status",
    "agent",
    "commodity",
    "market",
    "selected_model",
    "latest_historical_date",
    "last_observed_price",
    "data_staleness_days",
    "data_status",
    "is_actionable",
    "forecast_horizon_observations",
    "forecast",
}

RISK_REQUIRED_KEYS = {
    "status",
    "agent",
    "commodity",
    "market",
    "generated_on",
    "observation_count",
    "price_risk",
    "data_risk",
    "forecast_risk",
    "overall_risk",
    "volatility",
    "trend",
    "data_reliability",
    "forecast_reliability",
    "warning_flags",
    "disclaimer",
}


# --------------------------------------------------
# VALIDATION HELPERS
# --------------------------------------------------

def validate_result(result, required_keys):
    if not isinstance(result, dict):
        return False, "Output is not a dictionary"

    missing = required_keys - set(result.keys())

    if missing:
        return False, "Missing keys: " + ", ".join(sorted(missing))

    if str(result.get("status", "")).lower() in {"error", "failed", "failure"}:
        return False, "Agent returned an error status"

    return True, ""


# --------------------------------------------------
# MAIN TEST
# --------------------------------------------------

def main():

    print("\n==============================================")
    print("     MANDIMIND COMBINED AGENT INTERFACE TEST")
    print("==============================================")

    metadata_files = [find_series_metadata(row["Commodity"], row["Market"])[1] for row in active_series()]

    if not metadata_files:
        print("\nERROR: No model metadata files found.")
        return

    print(f"\nSeries found: {len(metadata_files)}")
    print("Testing Forecasting Agent + Risk Assessment Agent")

    results = []

    for index, metadata_file in enumerate(metadata_files, start=1):

        print("\n----------------------------------------------")

        commodity = "UNKNOWN"
        market = "UNKNOWN"

        forecast = None
        risk = None

        forecast_ok = False
        risk_ok = False

        forecast_error = ""
        risk_error = ""

        try:
            with open(metadata_file, "r", encoding="utf-8") as file:
                metadata = json.load(file)

            commodity = metadata["commodity"]
            market = metadata["market"]

        except Exception as error:
            message = f"Metadata error: {error}"

            results.append({
                "Commodity": commodity,
                "Market": market,
                "Test_Status": "FAIL",
                "Forecast_Test": "NOT RUN",
                "Risk_Test": "NOT RUN",
                "Forecast_Model": "",
                "Data_Status": "",
                "Is_Actionable": "",
                "Forecast_Steps": 0,
                "Price_Risk": "",
                "Data_Risk": "",
                "Forecast_Risk": "",
                "Forecast_Reliability": "",
                "Overall_Risk": "",
                "Data_Reliability": "",
                "Warning_Count": 0,
                "Error": message,
            })

            print(message)
            continue

        print(f"[{index}/{len(metadata_files)}] {commodity} - {market}")

        # ------------------------------------------
        # 1. TEST PRICE FORECASTING AGENT
        # ------------------------------------------

        try:
            forecast = get_forecast(commodity, market, steps=7)

            forecast_ok, forecast_error = validate_result(
                forecast,
                FORECAST_REQUIRED_KEYS
            )

            if forecast_ok:
                if not isinstance(forecast["forecast"], list):
                    forecast_ok = False
                    forecast_error = "Forecast output is not a list"

                elif len(forecast["forecast"]) != 7:
                    forecast_ok = False
                    forecast_error = (
                        f"Expected 7 forecast steps, "
                        f"received {len(forecast['forecast'])}"
                    )

                elif not isinstance(forecast["is_actionable"], bool):
                    forecast_ok = False
                    forecast_error = "is_actionable is not a boolean"

            print(
                "Forecasting Agent:",
                "PASS" if forecast_ok else f"FAIL - {forecast_error}"
            )

        except Exception as error:
            forecast_error = str(error)
            print(f"Forecasting Agent: FAIL - {forecast_error}")

        # ------------------------------------------
        # 2. TEST RISK ASSESSMENT AGENT
        # ------------------------------------------

        try:
            risk = get_risk_assessment(commodity, market)

            risk_ok, risk_error = validate_result(
                risk,
                RISK_REQUIRED_KEYS
            )

            if forecast_ok and risk["forecast_reliability"].get("evaluated_model") != forecast["selected_model"]:
                risk_ok, risk_error = False, "Forecast and risk evaluated different models"

            if risk_ok and not isinstance(risk["warning_flags"], list):
                risk_ok = False
                risk_error = "warning_flags is not a list"

            print(
                "Risk Assessment Agent:",
                "PASS" if risk_ok else f"FAIL - {risk_error}"
            )

        except Exception as error:
            risk_error = str(error)
            print(f"Risk Assessment Agent: FAIL - {risk_error}")

        # ------------------------------------------
        # 3. CHECK CROP AND MARKET CONSISTENCY
        # ------------------------------------------

        if forecast_ok:
            if (
                forecast["commodity"] != commodity
                or forecast["market"] != market
            ):
                forecast_ok = False
                forecast_error = "Forecast crop/market mismatch"

        if risk_ok:
            if (
                risk["commodity"] != commodity
                or risk["market"] != market
            ):
                risk_ok = False
                risk_error = "Risk crop/market mismatch"

        combined_ok = forecast_ok and risk_ok

        # ------------------------------------------
        # 4. COLLECT RESULTS
        # ------------------------------------------

        results.append({
            "Commodity": commodity,
            "Market": market,
            "Test_Status": "PASS" if combined_ok else "FAIL",

            "Forecast_Test": "PASS" if forecast_ok else "FAIL",
            "Risk_Test": "PASS" if risk_ok else "FAIL",

            "Forecast_Model": (
                forecast.get("selected_model", "")
                if forecast else ""
            ),

            "Data_Status": (
                forecast.get("data_status", "")
                if forecast else ""
            ),

            "Is_Actionable": (
                forecast.get("is_actionable", "")
                if forecast else ""
            ),

            "Forecast_Steps": (
                len(forecast.get("forecast", []))
                if forecast and isinstance(forecast.get("forecast"), list)
                else 0
            ),

            "Price_Risk": (
                risk.get("price_risk", "")
                if risk else ""
            ),

            "Data_Risk": (
                risk.get("data_risk", "")
                if risk else ""
            ),

            "Forecast_Risk": (
                risk.get("forecast_risk", "")
                if risk else ""
            ),

            "Forecast_Reliability": (
                risk.get("forecast_reliability", "")
                if risk else ""
            ),

            "Overall_Risk": (
                risk.get("overall_risk", "")
                if risk else ""
            ),

            "Data_Reliability": (
                risk.get("data_reliability", "")
                if risk else ""
            ),

            "Warning_Count": (
                len(risk.get("warning_flags", []))
                if risk and isinstance(risk.get("warning_flags"), list)
                else 0
            ),

            "Error": "; ".join(
                error for error in [forecast_error, risk_error] if error
            ),
        })

        print("Combined Result:", "PASS" if combined_ok else "FAIL")

    # --------------------------------------------------
    # SAVE REPORT
    # --------------------------------------------------

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    report = pd.DataFrame(results)
    report.to_csv(OUTPUT_FILE, index=False)

    total = len(report)
    passed = (report["Test_Status"] == "PASS").sum()
    failed = total - passed

    print("\n==============================================")
    print("             FINAL TEST SUMMARY")
    print("==============================================")

    print(f"Total series tested : {total}")
    print(f"Passed              : {passed}")
    print(f"Failed              : {failed}")

    print("\nForecasting Agent:")
    print(report["Forecast_Test"].value_counts().to_string())

    print("\nRisk Assessment Agent:")
    print(report["Risk_Test"].value_counts().to_string())

    print("\nOverall Risk Distribution:")
    print(report["Overall_Risk"].value_counts().to_string())

    print("\nForecast Model Distribution:")
    print(report["Forecast_Model"].value_counts().to_string())

    print("\nReport saved to:")
    print(OUTPUT_FILE)

    if failed == 0:
        print("\nALL COMBINED AGENT INTERFACE TESTS PASSED.")
    else:
        print("\nSOME TESTS FAILED. CHECK THE ERROR COLUMN.")


if __name__ == "__main__":
    main()
