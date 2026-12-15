
import json
import re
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

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

sys.path.insert(0, str(PROJECT_ROOT))
from agents.price_forecasting.forecast_calendar_adapter import active_series
from agents.price_forecasting.predict_multi_series import find_series_metadata

from agents.price_forecasting.risk_assessment_agent import (
    get_risk_assessment,
)


# --------------------------------------------------
# HELPERS
# --------------------------------------------------

def normalize_key(value):
    return re.sub(r"[^a-z0-9]", "", str(value).lower())


def find_value(data, possible_keys):
    """Find a matching field anywhere inside a nested dictionary."""

    wanted = {normalize_key(key) for key in possible_keys}

    if isinstance(data, dict):
        for key, value in data.items():
            if normalize_key(key) in wanted:
                if isinstance(value, dict):
                    for subkey in ("level", "status", "value", "rating"):
                        if subkey in value:
                            return value[subkey]
                return value

        for value in data.values():
            result = find_value(value, possible_keys)
            if result is not None:
                return result

    elif isinstance(data, list):
        for item in data:
            result = find_value(item, possible_keys)
            if result is not None:
                return result

    return None


def count_warnings(data):
    """Count warning messages, including warning_flags."""

    if isinstance(data, dict):
        for key, value in data.items():
            if normalize_key(key) in {
                "warnings",
                "warning",
                "warningflags"
            }:
                if isinstance(value, list):
                    return len(value)
                if isinstance(value, str):
                    return 1 if value.strip() else 0

        for value in data.values():
            result = count_warnings(value)
            if result > 0:
                return result

    elif isinstance(data, list):
        return len(data)

    return 0


# --------------------------------------------------
# LOAD ALL SELECTED SERIES
# --------------------------------------------------

metadata_files = [find_series_metadata(row["Commodity"], row["Market"])[1] for row in active_series()]

print("\n============================================")
print("MANDIMIND RISK ASSESSMENT BATCH VALIDATION")
print("============================================")

print(f"\nMetadata files found: {len(metadata_files)}")

if not metadata_files:
    raise FileNotFoundError(
        f"No metadata files found in: {METADATA_DIR}"
    )

results = []
passed = 0
failed = 0


# --------------------------------------------------
# TEST EACH CROP-MARKET SERIES
# --------------------------------------------------

for index, metadata_file in enumerate(metadata_files, start=1):

    print("\n--------------------------------------------")
    print(f"TEST {index}/{len(metadata_files)}")
    print(f"File: {metadata_file.name}")

    try:
        with open(metadata_file, "r", encoding="utf-8") as file:
            metadata = json.load(file)

        commodity = metadata.get("commodity")
        market = metadata.get("market")

        if not commodity or not market:
            raise ValueError(
                "Commodity or market missing from metadata."
            )

        print(f"Crop: {commodity}")
        print(f"Market: {market}")

        response = get_risk_assessment(commodity, market)

        if not isinstance(response, dict):
            raise TypeError(
                "Risk assessment did not return a dictionary."
            )

        response_status = find_value(
            response, ["status", "response_status"]
        )

        if str(response_status).lower() in {
            "error", "failed", "failure"
        }:
            raise RuntimeError(
                f"Agent returned error status: {response_status}"
            )

        price_risk = find_value(
            response,
            ["price_risk", "price_risk_level", "volatility_risk"]
        )

        data_risk = find_value(
            response,
            ["data_risk", "data_reliability", "data_reliability_level"]
        )

        forecast_risk = find_value(
            response,
            [
                "forecast_risk",
                "forecast_reliability",
                "forecast_reliability_level"
            ]
        )

        overall_risk = find_value(
            response,
            ["overall_risk", "overall_risk_level"]
        )

        reliability = find_value(
            response,
            [
                "data_reliability",
                "data_reliability_level",
                "reliability",
                "reliability_status"
            ]
        )

        warning_count = count_warnings(response)

        passed += 1

        print("RESULT: PASS")
        print(f"Price risk: {price_risk}")
        print(f"Data risk: {data_risk}")
        print(f"Forecast reliability: {forecast_risk}")
        print(f"Overall risk: {overall_risk}")
        print(f"Warnings found: {warning_count}")

        results.append({
            "Commodity": commodity,
            "Market": market,
            "Test_Status": "PASS",
            "Price_Risk": price_risk,
            "Data_Risk": data_risk,
            "Forecast_Reliability": forecast_risk,
            "Overall_Risk": overall_risk,
            "Reliability": reliability,
            "Warning_Count": warning_count,
            "Error": ""
        })

    except Exception as error:

        failed += 1

        print("RESULT: FAIL")
        print(f"Error: {error}")

        results.append({
            "Commodity": metadata.get("commodity", "")
            if "metadata" in locals() else "",
            "Market": metadata.get("market", "")
            if "metadata" in locals() else "",
            "Test_Status": "FAIL",
            "Price_Risk": None,
            "Data_Risk": None,
            "Forecast_Reliability": None,
            "Overall_Risk": None,
            "Reliability": None,
            "Warning_Count": None,
            "Error": str(error)
        })


# --------------------------------------------------
# SAVE REPORT
# --------------------------------------------------

report = pd.DataFrame(results)

report_path = OUTPUT_DIR / "risk_assessment_batch_test.csv"
report.to_csv(report_path, index=False)


# --------------------------------------------------
# FINAL SUMMARY
# --------------------------------------------------

print("\n============================================")
print("FINAL RISK ASSESSMENT TEST SUMMARY")
print("============================================")

print(f"Total series: {len(metadata_files)}")
print(f"Passed: {passed}")
print(f"Failed: {failed}")

print(f"\nReport saved to:\n{report_path}")

if not report.empty:
    print("\nOVERALL RISK DISTRIBUTION:")
    print(
        report["Overall_Risk"]
        .fillna("NOT REPORTED")
        .value_counts()
        .to_string()
    )

    print("\nFORECAST RELIABILITY DISTRIBUTION:")
    print(
        report["Forecast_Reliability"]
        .fillna("NOT REPORTED")
        .value_counts()
        .to_string()
    )

if failed == 0 and passed == len(metadata_files):
    print("\nALL RISK ASSESSMENT INTERFACE TESTS PASSED.")
else:
    print("\nSOME TESTS FAILED. CHECK THE ERROR COLUMN IN THE REPORT.")
