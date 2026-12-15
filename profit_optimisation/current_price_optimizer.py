
# current_price_optimizer.py

from datetime import date
from math import isfinite

import pandas as pd

from .decision_engine import evaluate_mandis


def validate_current_price(mandi, as_of_date=None):
    """
    Check whether a mandi has a usable same-day price.
    """

    today = as_of_date or date.today()

    source = str(
        mandi.get("data_source", "")
    ).strip().upper()

    # Reject historical fallback and unknown sources
    if source == "HISTORICAL_FALLBACK":
        return False, "No CSV price recorded for today"
    if source not in {"DAILY_CSV", "LIVE_API"}:
        return False, "Reliable live price unavailable"

    # Validate observation date
    raw_date = mandi.get("latest_date")

    if raw_date is None:
        return False, "Price observation date unavailable"

    try:
        # Handle ISO dates separately to avoid ambiguity
        date_text = str(raw_date).strip()

        try:
            observation_date = date.fromisoformat(
                date_text[:10]
            )
        except ValueError:
            parsed_date = pd.to_datetime(
                date_text,
                dayfirst=True,
                errors="coerce"
            )

            if pd.isna(parsed_date):
                return False, "Invalid price observation date"

            observation_date = parsed_date.date()

    except (ValueError, TypeError, OverflowError):
        return False, "Invalid price observation date"

    if observation_date > today:
        return False, "Price observation date is in the future"

    if observation_date < today:
        return False, "No CSV price recorded for today" if source == "DAILY_CSV" else "Live price is not from today"

    # Validate modal price
    try:
        price = float(mandi["current_modal_price"])

        if not isfinite(price) or price <= 0:
            return False, "Invalid current modal price"

    except (KeyError, ValueError, TypeError, OverflowError):
        return False, "Invalid current modal price"

    return True, None


def evaluate_immediate_selling(
    mandis,
    quantity_quintals,
    existing_spoilage_rate,
    fixed_transport_charge,
    transport_cost_per_km,
    handling_cost_per_quintal,
    other_costs=0,
    max_distance_km=50,
    as_of_date=None
):
    """
    Evaluate immediate selling using same-day prices.
    """

    today = as_of_date or date.today()

    eligible_mandis = []
    excluded_options = []

    for mandi in mandis:

        mandi_name = mandi.get("mandi_name", "Unknown")

        # 1. Validate road distance
        try:
            distance = float(mandi["road_distance_km"])

            if (
                not isfinite(distance)
                or distance < 0
                or distance > max_distance_km
            ):
                raise ValueError("Invalid distance")

        except (KeyError, TypeError, ValueError, OverflowError):

            excluded_options.append({
                "mandi_name": mandi_name,
                "selling_date": today.isoformat(),
                "reason": "Invalid or ineligible road distance"
            })

            continue

        # 2. Validate current price
        valid, reason = validate_current_price(
            mandi,
            as_of_date=today
        )

        if not valid:

            excluded_options.append({
                "mandi_name": mandi_name,
                "selling_date": today.isoformat(),
                "data_source": mandi.get("data_source"),
                "latest_date": mandi.get("latest_date"),
                "reason": reason
            })

            continue

        # Preserve original market data
        valid_mandi = mandi.copy()

        valid_mandi["road_distance_km"] = distance
        valid_mandi["current_modal_price"] = float(
            mandi["current_modal_price"]
        )

        eligible_mandis.append(valid_mandi)

    # 3. Reuse existing decision engine
    result = evaluate_mandis(
        mandis=eligible_mandis,
        quantity_quintals=quantity_quintals,
        storage_days=0,
        spoilage_rate=existing_spoilage_rate,
        fixed_transport_charge=fixed_transport_charge,
        transport_cost_per_km=transport_cost_per_km,
        storage_cost_per_quintal_per_day=0,
        handling_cost_per_quintal=handling_cost_per_quintal,
        other_costs=other_costs,
        max_distance_km=max_distance_km,
        selling_date=today.isoformat()
    )

    selling_options = []

    # 4. Standardize output
    for mandi in result.get("ranked_mandis", []):

        option = mandi.copy()

        option.update({
            "selling_date": today.isoformat(),
            "storage_days": 0,
            "selling_type": "IMMEDIATE",
            "cumulative_spoilage_rate": existing_spoilage_rate,
            "selected_model": None,
            "forecast_warning": None
        })

        selling_options.append(option)

    # Preserve calendar-related exclusions
    for excluded in result.get("excluded_mandis", []):

        excluded_options.append({
            **excluded,
            "selling_date": today.isoformat()
        })

    # 5. Rank immediate selling options
    selling_options.sort(
        key=lambda option: (
            -option["net_profit"],
            option["road_distance_km"]
        )
    )

    profitable_options = [
        option for option in selling_options
        if option["net_profit"] > 0
    ]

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
