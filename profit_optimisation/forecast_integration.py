
# forecast_integration.py

from datetime import date
from math import isfinite

from agents.price_forecasting.forecasting_agent import get_forecast
from agents.price_forecasting.risk_assessment_agent import get_risk_assessment


def fetch_mandi_forecast(crop, mandi_name, steps=7):
    """
    Fetch and validate forecasts from Member 2's agent.
    """

    try:
        result = get_forecast(
            commodity=crop,
            market=mandi_name,
            steps=steps
        )

        # Reject stale or non-actionable forecasts
        if not result.get("is_actionable", False):
            return {
                "status": "NON_ACTIONABLE",
                "mandi_name": mandi_name,
                "selected_model": result.get("selected_model"),
                "data_status": result.get("data_status"),
                "data_staleness_days": result.get("data_staleness_days"),
                "forecast": [],
                "warning": result.get("warning")
            }

        valid_forecasts = []
        today = date.today()

        for prediction in result.get("forecast", []):

            selling_date = date.fromisoformat(
                prediction["estimated_date"]
            )

            predicted_price = float(
                prediction["predicted_modal_price"]
            )

            # Reject past dates and invalid prices
            if selling_date <= today:
                continue

            if not isfinite(predicted_price) or predicted_price <= 0:
                continue

            storage_days = (selling_date - today).days

            valid_forecasts.append({
                "selling_date": selling_date.isoformat(),
                "predicted_price": predicted_price,
                "storage_days": storage_days,
                "date_is_estimated": prediction.get(
                    "date_is_estimated", True
                )
            })

        return {
            "status": (
                "SUCCESS" if valid_forecasts
                else "NO_VALID_FORECASTS"
            ),
            "mandi_name": mandi_name,
            "selected_model": result.get("selected_model"),
            "data_status": result.get("data_status"),
            "calendar_status": result.get("calendar_status"),
            "forecast": valid_forecasts,
            "warning": result.get("warning")
        }

    except Exception as error:
        return {
            "status": "FORECAST_UNAVAILABLE",
            "mandi_name": mandi_name,
            "forecast": [],
            "warning": str(error)
        }


def fetch_mandi_risk(crop, mandi_name):
    """
    Fetch risk assessment from Member 2's agent.
    """

    try:
        result = get_risk_assessment(
            commodity=crop,
            market=mandi_name
        )

        return {
            "status": result.get("status", "UNKNOWN"),
            "mandi_name": mandi_name,
            "evaluated_model": result.get("forecast_reliability", {}).get("evaluated_model"),
            "last_observation": result.get("data_reliability", {}).get("latest_observation_date"),
            "price_risk": result.get("price_risk", "UNKNOWN"),
            "data_risk": result.get("data_risk", "UNKNOWN"),
            "forecast_risk": result.get("forecast_risk", "UNKNOWN"),
            "overall_risk": result.get("overall_risk", "UNKNOWN"),
            "trend": result.get("trend", {}).get(
                "trend", "UNKNOWN"
            ),
            "warning_flags": result.get("warning_flags", [])
        }

    except Exception as error:
        return {
            "status": "RISK_UNAVAILABLE",
            "mandi_name": mandi_name,
            "overall_risk": "UNKNOWN",
            "warning_flags": [str(error)]
        }


# Independent testing
if __name__ == "__main__":

    import json

    crop = "Tomato"
    mandi_name = "Ramanagara APMC"

    forecast = fetch_mandi_forecast(crop, mandi_name)

    print("\nFORECAST INTEGRATION RESULT")
    print("---------------------------")
    print(json.dumps(forecast, indent=4))

    risk = fetch_mandi_risk(crop, mandi_name)

    print("\nRISK INTEGRATION RESULT")
    print("-----------------------")
    print(json.dumps(risk, indent=4))
