
"""
MandiMind Forecasting Agent
Reusable interface for other MandiMind agents.

Uses the trained multi-series models and metadata
from predict_multi_series.py.
"""

import json
from datetime import date, datetime
from pathlib import Path

import pandas as pd

# Support both direct execution and package imports.
try:
    from .predict_multi_series import generate_forecast
except ImportError:
    from predict_multi_series import generate_forecast


def serialize_value(value):

    if isinstance(value, (date, datetime)):

        return value.isoformat()

    if hasattr(value, "item"):

        return value.item()

    return value


def get_forecast(
    commodity,
    market,
    steps=7
):
    """
    Request a forecast for a particular crop and mandi.

    Parameters
    ----------
    commodity : str
        Crop name, e.g. Tomato.

    market : str
        Mandi name, e.g. Kolar.

    steps : int
        Number of future observations to forecast.

    Returns
    -------
    dict
        Structured forecast response for other agents.
    """

    if not commodity or not market:

        raise ValueError(
            "Both commodity and market are required."
        )

    if not isinstance(steps, int) or steps < 1:

        raise ValueError(
            "Steps must be a positive integer."
        )

    # Generate predictions using the existing pipeline.
    forecast_df = generate_forecast(
        commodity=commodity,
        market=market,
        steps=steps
    )

    if forecast_df.empty:

        raise ValueError(
            "Forecast generation returned no predictions."
        )

    # Extract common information.
    first_row = forecast_df.iloc[0]

    selected_model = first_row["Selected_Model"]

    latest_date = serialize_value(
        first_row["Latest_Historical_Date"]
    )

    staleness = int(
        first_row["Data_Staleness_Days"]
    )

    data_status = first_row["Data_Status"]
    expected_sessions_stale = int(
        first_row.get(
            "Expected_Trade_Sessions_Since_Last_Observation", 0
        )
    )
    bridged_sessions = int(
        first_row.get("Forecast_Bridged_Sessions", 0)
    )
    calendar_status = first_row.get("Calendar_Status", "UNKNOWN")

    # Convert predictions into ordinary Python dictionaries.
    predictions = []

    for _, row in forecast_df.iterrows():

        predictions.append({

            "forecast_step": int(
                row["Forecast_Step"]
            ),

            "estimated_date": serialize_value(
                row["Estimated_Date"]
            ),

            "predicted_modal_price": float(
                row["Predicted_Modal_Price"]
            ),

            "date_is_estimated": bool(
                row["Date_Is_Estimated"]
            ),
        })

    # Structured response.
    result = {

        "status": "success",

        "agent": "Price Forecasting Agent",

        "commodity": commodity,

        "market": market,

        "selected_model": selected_model,

        "latest_historical_date": latest_date,

        "last_observed_price": float(
            first_row["Last_Observed_Price"]
        ),

        "data_staleness_days": staleness,

        "data_status": data_status,

        "expected_trade_sessions_since_last_observation": expected_sessions_stale,

        "forecast_bridged_sessions": bridged_sessions,

        "calendar_status": calendar_status,

        "forecast_date_basis": first_row.get(
            "Forecast_Date_Basis", "UNKNOWN"
        ),

        "is_actionable": (
            data_status == "RECENT" and bridged_sessions <= 2
        ),

        "forecast_horizon_observations": steps,

        "forecast": predictions,

        "warning": " ".join(
            message for message in [
                (
                    "Historical data is stale. Do not treat predictions "
                    "as current market prices."
                    if data_status == "STALE" else ""
                ),
                (
                    f"{bridged_sessions} unobserved open selling session(s) "
                    "were recursively forecast before the future horizon."
                    if bridged_sessions > 0 else ""
                ),
                (
                    "Mandi calendar is provisional; confirm actual "
                    "selling dates locally."
                    if calendar_status != "VERIFIED" else ""
                ),
            ]
            if message
        ) or None,

        "disclaimer": (
            "Forecasts are estimates, not guaranteed prices. Forecast "
            "dates follow the configured mandi operating calendar, which "
            "may be provisional and must be independently verified."
        ),
    }

    if __package__:
        from .intervals import attach
    else:
        from intervals import attach
    attach(result, str(first_row["Market"]))
    return result


def save_forecast_response(
    result,
    output_path=None
):

    if output_path is None:

        output_path = (
            Path(__file__).resolve().parent
            / "results"
            / "predictions"
            / "latest_agent_response.json"
        )

    output_path = Path(output_path)

    output_path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with open(
        output_path,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            result,
            file,
            indent=4,
            ensure_ascii=False
        )

    print(
        "\nStructured forecast response saved:",
        output_path
    )


if __name__ == "__main__":

    # Example standalone test.
    result = get_forecast(
        commodity="Tomato",
        market="Kolar",
        steps=7
    )

    print("\n========== AGENT RESPONSE ==========")

    print(
        json.dumps(
            result,
            indent=4,
            ensure_ascii=False
        )
    )

    save_forecast_response(result)
