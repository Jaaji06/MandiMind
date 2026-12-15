
# selling_time_optimizer.py

from datetime import date
from math import isfinite

from .decision_engine import evaluate_mandis
from .spoilage_calculator import calculate_total_spoilage


def evaluate_selling_options(
    mandis,
    forecasts_by_mandi,
    quantity_quintals,
    daily_spoilage_rate,
    max_storage_days,
    fixed_transport_charge,
    transport_cost_per_km,
    storage_cost_per_quintal_per_day,
    handling_cost_per_quintal,
    other_costs=0,
    max_distance_km=50,
    as_of_date=None,
    existing_spoilage_rate=0.0
):
    """
    Compare future selling options using predicted prices,
    storage costs, spoilage and road distance.
    """

    today = as_of_date or date.today()

    # Validate existing spoilage, daily spoilage
    # and maximum storage duration
    calculate_total_spoilage(
    existing_spoilage_rate=existing_spoilage_rate,
    daily_spoilage_rate=daily_spoilage_rate,
    storage_days=max_storage_days
    )

    selling_options = []
    excluded_options = []

    for mandi in mandis:

        mandi_name = mandi["mandi_name"]
        district = mandi["district"]
        distance = mandi.get("road_distance_km")

        # 1. Check distance eligibility
        if (
            distance is None
            or not isfinite(distance)
            or distance < 0
            or distance > max_distance_km
        ):
            excluded_options.append({
                "mandi_name": mandi_name,
                "reason": "Invalid or ineligible road distance"
            })
            continue

        # 2. Retrieve forecast response
        key = (
            district.strip().lower(),
            mandi_name.strip().lower()
        )

        forecast_result = forecasts_by_mandi.get(key)

        if (
            not forecast_result
            or forecast_result.get("status") != "SUCCESS"
        ):
            excluded_options.append({
                "mandi_name": mandi_name,
                "reason": "Actionable forecast unavailable",
                "warning": (
                    forecast_result.get("warning")
                    if forecast_result else None
                )
            })
            continue

        # 3. Evaluate each forecast selling date
        for forecast in forecast_result.get("forecast", []):

            selling_date = date.fromisoformat(
                forecast["selling_date"]
            )

            storage_days = (selling_date - today).days

            predicted_price = float(
                forecast["predicted_price"]
            )

            # Reject invalid selling dates
            if storage_days <= 0:
                excluded_options.append({
                    "mandi_name": mandi_name,
                    "selling_date": selling_date.isoformat(),
                    "reason": "Selling date is not in the future"
                })
                continue

            # Enforce farmer's maximum storage duration
            if storage_days > max_storage_days:
                excluded_options.append({
                    "mandi_name": mandi_name,
                    "selling_date": selling_date.isoformat(),
                    "reason": "Maximum storage duration exceeded"
                })
                continue

            # Validate predicted price
            if (
                not isfinite(predicted_price)
                or predicted_price <= 0
            ):
                excluded_options.append({
                    "mandi_name": mandi_name,
                    "selling_date": selling_date.isoformat(),
                    "reason": "Invalid predicted price"
                })
                continue

            # 4. Calculate combined spoilage
            cumulative_spoilage = calculate_total_spoilage(
                existing_spoilage_rate=existing_spoilage_rate,
                daily_spoilage_rate=daily_spoilage_rate,
                storage_days=storage_days
                )

            # Create a copy to preserve original market data
            forecast_mandi = mandi.copy()

            forecast_mandi["current_modal_price"] = (
                predicted_price
            )

            forecast_mandi["data_source"] = "FORECAST"

            # 5. Reuse existing decision engine
            result = evaluate_mandis(
                mandis=[forecast_mandi],
                quantity_quintals=quantity_quintals,
                storage_days=storage_days,
                spoilage_rate=cumulative_spoilage,
                fixed_transport_charge=fixed_transport_charge,
                transport_cost_per_km=transport_cost_per_km,
                storage_cost_per_quintal_per_day=(
                    storage_cost_per_quintal_per_day
                ),
                handling_cost_per_quintal=(
                    handling_cost_per_quintal
                ),
                other_costs=other_costs,
                max_distance_km=max_distance_km,
                selling_date=selling_date.isoformat()
            )

            # Preserve exclusion reasons
            if not result.get("ranked_mandis"):
                for excluded in result.get(
                    "excluded_mandis", []
                ):
                    excluded_options.append({
                        **excluded,
                        "selling_date": selling_date.isoformat()
                    })
                continue

            # 6. Store evaluated selling option
            option = result["ranked_mandis"][0].copy()

            option.update({
                "selling_date": selling_date.isoformat(),
                "storage_days": storage_days,
                "selling_type": "FUTURE",
                "existing_spoilage_rate": existing_spoilage_rate,
                "daily_spoilage_rate": daily_spoilage_rate,
                "cumulative_spoilage_rate": cumulative_spoilage,
                "selected_model": forecast_result.get(
                    "selected_model"
                ),
                "calendar_status": forecast_result.get(
                    "calendar_status", "UNKNOWN"
                ),
                "forecast_warning": forecast_result.get(
                    "warning"
                )
            })

            selling_options.append(option)

    # 7. Rank all mandi-date combinations
    selling_options.sort(
        key=lambda option: (
            -option["net_profit"],
            option["storage_days"],
            option["road_distance_km"]
        )
    )

    profitable_options = [
        option for option in selling_options
        if option["net_profit"] > 0
    ]

    # 8. Return final result
    if not selling_options:
        status = "NO_ELIGIBLE_SELLING_OPTIONS"

    elif not profitable_options:
        status = "NO_PROFITABLE_SELLING_OPTIONS"

    else:
        status = "SUCCESS"

    return {
        "status": status,
        "best_selling_option": (
            profitable_options[0]
            if profitable_options else None
        ),
        "ranked_selling_options": selling_options,
        "excluded_options": excluded_options
    }

