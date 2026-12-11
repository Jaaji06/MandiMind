# decision_engine.py

from market_intelligence.src.mandi_calendar import is_mandi_operating_day
from .cost_calculator import calculate_total_costs
from .profit_calculator import calculate_net_profit
from .distance import (
    filter_nearby_mandis,
    DEFAULT_MAX_DISTANCE_KM
)


def evaluate_mandis(
    mandis,
    quantity_quintals,
    storage_days,
    spoilage_rate,
    fixed_transport_charge,
    transport_cost_per_km,
    storage_cost_per_quintal_per_day,
    handling_cost_per_quintal,
    other_costs=0,
    max_distance_km=DEFAULT_MAX_DISTANCE_KM,
    selling_date=None
):
    """
    Compare eligible mandis based on expected net profit.
    Road distance must be supplied for every mandi.
    """

    # 1. Separate mandis with known and unknown distances
    known_distance_mandis = [
        mandi for mandi in mandis
        if mandi.get("road_distance_km") is not None
    ]

    excluded_mandis = [
        {
            "mandi_name": mandi.get("mandi_name", "Unknown"),
            "reason": "Road distance unavailable"
        }
        for mandi in mandis
        if mandi.get("road_distance_km") is None
    ]

    # 2. Filter mandis using the travel limit
    eligible_mandis = filter_nearby_mandis(
        known_distance_mandis,
        max_distance_km
    )

    # Record mandis outside the travel limit
    eligible_names = {id(mandi) for mandi in eligible_mandis}

    for mandi in known_distance_mandis:
        if id(mandi) not in eligible_names:
            excluded_mandis.append({
                "mandi_name": mandi.get("mandi_name", "Unknown"),
                "road_distance_km": mandi["road_distance_km"],
                "reason": "Beyond maximum travel distance"
            })

    # 3. Check whether eligible mandis are open on the selling date
    # If no selling date is provided, keep all distance-eligible mandis.
    calendar_eligible_mandis = eligible_mandis.copy()

    if selling_date is not None:

        calendar_eligible_mandis = []

        for mandi in eligible_mandis:

            try:
                calendar_district = mandi["district"]

                # Ramanagara APMC is grouped under Bengaluru in our dataset
                if mandi["mandi_name"].strip().lower() == "ramanagara apmc":
                    calendar_district = "Bengaluru"

                is_open = is_mandi_operating_day(
                    district=calendar_district,
                    mandi_name=mandi["mandi_name"],
                    selling_date=selling_date
                    )

                if is_open:
                    calendar_eligible_mandis.append(mandi)

                else:
                    excluded_mandis.append({
                    "mandi_name": mandi["mandi_name"],
                    "reason": f"Not operating on {selling_date}"
                    })

            except ValueError:
                excluded_mandis.append({
                "mandi_name": mandi.get("mandi_name", "Unknown"),
                "reason": "Operating schedule unavailable"
                })

    eligible_mandis = calendar_eligible_mandis
    if not eligible_mandis:
        return {
            "status": "NO_ELIGIBLE_MANDIS",
            "message": "No mandis passed the distance and operating-day eligibility checks.",
            "best_mandi": None,
            "ranked_mandis": [],
            "excluded_mandis": excluded_mandis
        }

    # 4. Calculate profit for each eligible mandi
    results = []

    for mandi in eligible_mandis:

        selling_price = mandi["current_modal_price"]
        distance = mandi["road_distance_km"]

        # Calculate all expenses
        costs = calculate_total_costs(
            distance_km=distance,
            quantity_quintals=quantity_quintals,
            storage_days=storage_days,
            fixed_transport_charge=fixed_transport_charge,
            transport_cost_per_km=transport_cost_per_km,
            storage_cost_per_quintal_per_day=storage_cost_per_quintal_per_day,
            handling_cost_per_quintal=handling_cost_per_quintal,
            other_costs=other_costs
        )

        # Calculate net profit
        profit = calculate_net_profit(
            quantity_quintals=quantity_quintals,
            selling_price_per_quintal=selling_price,
            spoilage_rate=spoilage_rate,
            total_costs=costs
        )

        results.append({
            "mandi_name": mandi["mandi_name"],
            "district": mandi.get("district"),
            "road_distance_km": distance,
            "selling_price_per_quintal": selling_price,
            "total_expenses": costs["total_cost"],
            "saleable_quantity": profit["saleable_quantity"],
            "total_revenue": profit["total_revenue"],
            "net_profit": profit["net_profit"],
            "data_source": mandi.get("data_source", "NOT_SPECIFIED")
        })

    # 5. Rank mandis from highest to lowest net profit
    results.sort(
        key=lambda item: item["net_profit"],
        reverse=True
    )

    # 6. Check whether any mandi gives positive profit
    profitable_mandis = [
        mandi for mandi in results
        if mandi["net_profit"] > 0
    ]

    # 7. Return recommendation
    if not profitable_mandis:
        return {
            "status": "NO_PROFITABLE_MANDI",
            "message": "All eligible mandis result in a loss.",
            "maximum_distance_km": max_distance_km,
            "best_mandi": None,
            "best_available_mandi": results[0],
            "ranked_mandis": results,
            "excluded_mandis": excluded_mandis
        }

    return {
        "status": "SUCCESS",
        "maximum_distance_km": max_distance_km,
        "best_mandi": profitable_mandis[0],
        "ranked_mandis": results,
        "excluded_mandis": excluded_mandis
    }
    

# Test the decision engine independently
if __name__ == "__main__":

    sample_mandis = [
        {
            "mandi_name": "Ramanagara APMC",
            "district": "Ramanagara",
            "current_modal_price": 2000,
            "road_distance_km": 12,
            "data_source": "SAMPLE"
        },
        {
            "mandi_name": "Yeshwanthpur APMC",
            "district": "Bengaluru",
            "current_modal_price": 2400,
            "road_distance_km": 45,
            "data_source": "SAMPLE"
        },
        {
            "mandi_name": "Mysuru APMC",
            "district": "Mysuru",
            "current_modal_price": 2500,
            "road_distance_km": 65,
            "data_source": "SAMPLE"
        },
        {
            "mandi_name": "Kolar APMC",
            "district": "Kolar",
            "current_modal_price": 2200,
            "road_distance_km": None,
            "data_source": "SAMPLE"
        }
    ]

    recommendation = evaluate_mandis(
        mandis=sample_mandis,
        quantity_quintals=100,
        storage_days=2,
        spoilage_rate=0.05,
        fixed_transport_charge=500,
        transport_cost_per_km=15,
        storage_cost_per_quintal_per_day=3,
        handling_cost_per_quintal=5,
        other_costs=100,
        selling_date="2026-12-21"
    )

    print("\nMANDI PROFIT COMPARISON")
    print("-----------------------")

    print("Status:", recommendation["status"])

    if recommendation["best_mandi"]:
        print("\nBEST MANDI:")
        print(recommendation["best_mandi"]["mandi_name"])
        print(
            "Expected Net Profit: ₹",
            round(recommendation["best_mandi"]["net_profit"], 2)
        )

        print("\nRANKING:")

        for index, mandi in enumerate(
            recommendation["ranked_mandis"], start=1
        ):
            print(
                index,
                mandi["mandi_name"],
                "| Price: ₹", mandi["selling_price_per_quintal"],
                "| Distance:", mandi["road_distance_km"], "km",
                "| Net Profit: ₹", round(mandi["net_profit"], 2)
            )

    print("\nEXCLUDED MANDIS:")

    for mandi in recommendation["excluded_mandis"]:
        print(mandi)