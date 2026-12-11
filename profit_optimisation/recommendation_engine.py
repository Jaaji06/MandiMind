
# recommendation_engine.py

from datetime import date

from .current_price_optimizer import (
    evaluate_immediate_selling
)

from .selling_time_optimizer import (
    evaluate_selling_options
)


def generate_recommendation(
    mandis,
    forecasts_by_mandi,
    quantity_quintals,
    existing_spoilage_rate,
    daily_spoilage_rate,
    max_storage_days,
    fixed_transport_charge,
    transport_cost_per_km,
    storage_cost_per_quintal_per_day,
    handling_cost_per_quintal,
    other_costs=0,
    max_distance_km=50,
    as_of_date=None
):
    """
    Compare immediate and future selling options
    and recommend the highest expected net profit.
    """

    today = as_of_date or date.today()

    # 1. Evaluate immediate selling
    immediate_result = evaluate_immediate_selling(
        mandis=mandis,
        quantity_quintals=quantity_quintals,
        existing_spoilage_rate=existing_spoilage_rate,
        fixed_transport_charge=fixed_transport_charge,
        transport_cost_per_km=transport_cost_per_km,
        handling_cost_per_quintal=handling_cost_per_quintal,
        other_costs=other_costs,
        max_distance_km=max_distance_km,
        as_of_date=today
    )

    # 2. Evaluate future selling
    future_result = evaluate_selling_options(
        mandis=mandis,
        forecasts_by_mandi=forecasts_by_mandi,
        quantity_quintals=quantity_quintals,
        existing_spoilage_rate=existing_spoilage_rate,
        daily_spoilage_rate=daily_spoilage_rate,
        max_storage_days=max_storage_days,
        fixed_transport_charge=fixed_transport_charge,
        transport_cost_per_km=transport_cost_per_km,
        storage_cost_per_quintal_per_day=(
            storage_cost_per_quintal_per_day
        ),
        handling_cost_per_quintal=handling_cost_per_quintal,
        other_costs=other_costs,
        max_distance_km=max_distance_km,
        as_of_date=today
    )

    # 3. Combine all evaluated options
    immediate_options = immediate_result[
        "ranked_selling_options"
    ]

    future_options = future_result[
        "ranked_selling_options"
    ]

    all_options = immediate_options + future_options

    # 4. Rank by expected net profit
    all_options.sort(
        key=lambda option: (
            -option["net_profit"],
            option["storage_days"],
            option["road_distance_km"]
        )
    )

    # 5. Preserve exclusion reasons
    excluded_options = []

    for option in immediate_result["excluded_options"]:
        excluded_options.append({
            **option,
            "selling_type": "IMMEDIATE"
        })

    for option in future_result["excluded_options"]:
        excluded_options.append({
            **option,
            "selling_type": "FUTURE"
        })

    # 6. Identify best option in each category
    best_immediate = (
        immediate_options[0]
        if immediate_options else None
    )

    best_future = (
        future_options[0]
        if future_options else None
    )

    # 7. Calculate expected benefit of waiting
    benefit_of_waiting = None

    if best_immediate and best_future:

        benefit_of_waiting = round(
            best_future["net_profit"]
            - best_immediate["net_profit"],
            2
        )

    # 8. Select final profitable recommendation
    profitable_options = [
        option for option in all_options
        if option["net_profit"] > 0
    ]

    best_option = (
        profitable_options[0]
        if profitable_options else None
    )

    warnings = []

    if not immediate_options:
        warnings.append(
            "No eligible immediate-selling option "
            "with a reliable same-day price."
        )

    if not future_options:
        warnings.append(
            "No eligible actionable future-selling option."
        )

    # 9. Generate selling decision
    if not all_options:

        status = "NO_ELIGIBLE_SELLING_OPTIONS"

        decision = "INSUFFICIENT_DATA_OR_ELIGIBILITY"

        explanation = (
            "No selling option satisfies the "
            "current data and eligibility requirements."
        )

    elif not profitable_options:

        status = "NO_PROFITABLE_SELLING_OPTIONS"

        decision = "NO_PROFITABLE_OPTION"

        explanation = (
            "All evaluated selling options have "
            "zero or negative expected net profit."
        )

    elif best_option["selling_type"] == "IMMEDIATE":

        status = "SUCCESS"

        decision = "SELL_NOW"

        explanation = (
            "Immediate selling provides the highest "
            "expected net profit among evaluated options."
        )

    else:

        status = "SUCCESS"

        decision = "WAIT_AND_SELL"

        explanation = (
            "Future selling provides the highest "
            "expected net profit among evaluated options."
        )

    # 10. Return structured recommendation
    return {
        "status": status,
        "decision": decision,
        "reference_date": today.isoformat(),
        "explanation": explanation,

        "best_selling_option": best_option,

        "best_immediate_option": best_immediate,
        "best_future_option": best_future,

        "benefit_of_waiting": benefit_of_waiting,

        "total_evaluated_options": len(all_options),
        "immediate_options_count": len(immediate_options),
        "future_options_count": len(future_options),

        "ranked_selling_options": all_options,
        "excluded_options": excluded_options,

        "immediate_status": immediate_result["status"],
        "future_status": future_result["status"],

        "warnings": warnings
    }
