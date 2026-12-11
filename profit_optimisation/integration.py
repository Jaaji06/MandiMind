
from .search_orchestrator import run_intelligent_mandi_search


def run_profit_optimisation(
    crop,
    farmer_district,
    farmer_location,
    farmer_coordinates,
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
    forecast_steps=7
):
    """
    Recommend the most profitable eligible mandi and selling date.

    Integrates market intelligence, verified coordinates,
    road distances, price forecasting, storage costs,
    spoilage, operating calendars and risk assessment.

    Returns a structured recommendation dictionary
    suitable for dashboard and agent integration.
    """

    return run_intelligent_mandi_search(
        crop=crop,
        farmer_district=farmer_district,
        farmer_location=farmer_location,
        farmer_coordinates=farmer_coordinates,
        quantity_quintals=quantity_quintals,
        existing_spoilage_rate=existing_spoilage_rate,
        daily_spoilage_rate=daily_spoilage_rate,
        max_storage_days=max_storage_days,
        fixed_transport_charge=fixed_transport_charge,
        transport_cost_per_km=transport_cost_per_km,
        storage_cost_per_quintal_per_day=storage_cost_per_quintal_per_day,
        handling_cost_per_quintal=handling_cost_per_quintal,
        other_costs=other_costs,
        max_distance_km=max_distance_km,
        forecast_steps=forecast_steps
    )


def print_selling_option(option):

    if not option:
        print("No eligible option available.")
        return

    print("Mandi:", option["mandi_name"])
    print("District:", option["district"])
    print("Selling type:", option["selling_type"])
    print("Selling date:", option["selling_date"])
    print("Storage days:", option["storage_days"])
    print("Road distance:", option["road_distance_km"], "km")

    print(
        "Selling price per quintal: Rs.",
        round(option["selling_price_per_quintal"], 2)
    )

    print(
        "Saleable quantity:",
        round(option["saleable_quantity"], 2),
        "quintals"
    )

    print(
        "Total spoilage:",
        round(option["cumulative_spoilage_rate"] * 100, 2),
        "%"
    )

    print(
        "Total revenue: Rs.",
        round(option["total_revenue"], 2)
    )

    print(
        "Total expenses: Rs.",
        round(option["total_expenses"], 2)
    )

    print(
        "Expected net profit: Rs.",
        round(option["net_profit"], 2)
    )

    print("Price source:", option["data_source"])

    risk = option.get("risk_assessment", {})

    print(
        "Overall risk:",
        risk.get("overall_risk", "UNKNOWN")
    )

    print(
        "Selected forecasting model:",
        option.get("selected_model") or "Not applicable"
    )

    if option.get("forecast_warning"):
        print("Forecast warning:", option["forecast_warning"])


def print_recommendation(result):

    print("\nMANDIMIND FINAL RECOMMENDATION")
    print("==============================")

    print("Status:", result["status"])
    print("Decision:", result["decision"])
    print("Reference date:", result["reference_date"])
    print("Explanation:", result["explanation"])

    print("\nSEARCH SUMMARY")
    print("--------------")

    print("Search phase:", result["search_phase"])
    print("Search expanded:", result["search_expanded"])

    print(
        "Total crop-specific mandis:",
        result["total_crop_candidates"]
    )

    print(
        "Total evaluated options:",
        result["total_evaluated_options"]
    )

    print(
        "Immediate selling options:",
        result["immediate_options_count"]
    )

    print(
        "Future selling options:",
        result["future_options_count"]
    )

    print("\nBEST SELLING OPTION")
    print("-------------------")

    print_selling_option(
        result.get("best_selling_option")
    )

    print("\nBEST IMMEDIATE SELLING OPTION")
    print("-----------------------------")

    print_selling_option(
        result.get("best_immediate_option")
    )

    print("\nBEST FUTURE SELLING OPTION")
    print("--------------------------")

    print_selling_option(
        result.get("best_future_option")
    )

    benefit = result.get("benefit_of_waiting")

    if benefit is not None:

        print(
            "\nExpected benefit of waiting: Rs.",
            round(benefit, 2)
        )

    print("\nLOWER-RISK ALTERNATIVE")
    print("----------------------")

    print_selling_option(
        result.get("best_lower_risk_option")
    )

    tradeoff = result.get(
        "profit_tradeoff_for_lower_risk"
    )

    if tradeoff is not None:

        print(
            "Expected profit sacrificed for lower risk: Rs.",
            round(tradeoff, 2)
        )

    print("\nRANKED SELLING OPTIONS")
    print("----------------------")

    for index, option in enumerate(
        result["ranked_selling_options"],
        start=1
    ):

        print(
            index,
            "|", option["mandi_name"],
            "| Date:", option["selling_date"],
            "| Distance:", option["road_distance_km"], "km",
            "| Net profit: Rs.", round(option["net_profit"], 2),
            "| Risk:", option.get(
                "risk_assessment", {}
            ).get("overall_risk", "UNKNOWN")
        )

    print("\nEXCLUDED OPTIONS")
    print("----------------")

    for option in result["excluded_options"]:

        print(
            option.get("mandi_name", "Unknown"),
            "|", option.get("reason", "Unknown reason")
        )

    print("\nWARNINGS")
    print("--------")

    for warning in result.get("warnings", []):

        print("-", warning)

    print(
        "\nNote: Prices and profits are estimates. "
        "Confirm actual market operations and prices "
        "before making a selling decision."
    )


def main():

    print("\nMANDIMIND PROFIT OPTIMISATION AGENT")
    print("===================================")

    try:

        crop = input("Enter crop name: ").strip()

        farmer_district = input(
            "Enter farmer district: "
        ).strip()

        farmer_location = input(
            "Enter farmer city/town/village: "
        ).strip()

        latitude = float(input(
            "Enter farmer map latitude: "
        ))

        longitude = float(input(
            "Enter farmer map longitude: "
        ))

        quantity = float(input(
            "Enter quantity in quintals: "
        ))

        existing_spoilage_rate = float(input(
            "Enter existing spoilage percentage: "
        )) / 100

        daily_spoilage_rate = float(input(
            "Enter expected daily spoilage percentage: "
        )) / 100

        max_storage_days = int(input(
            "Enter maximum storage days (0 for immediate selling only): "
        ))

        max_distance_km = float(
            input("Enter maximum travel distance in km [50]: ")
            or "50"
        )

        print("\nCOST PARAMETERS")
        print("---------------")
        print("Press Enter to use the illustrative defaults.")

        fixed_transport_charge = float(
            input("Fixed transport charge [500]: ")
            or "500"
        )

        transport_cost_per_km = float(
            input("Transport cost per km [15]: ")
            or "15"
        )

        storage_cost_per_quintal_per_day = float(
            input("Storage cost per quintal per day [3]: ")
            or "3"
        )

        handling_cost_per_quintal = float(
            input("Handling cost per quintal [5]: ")
            or "5"
        )

        other_costs = float(
            input("Other expenses [100]: ")
            or "100"
        )

        if not crop or not farmer_district or not farmer_location:
            raise ValueError(
                "Crop, district and farmer location are required."
            )

        from math import isfinite

        numeric_values = [
            latitude,
            longitude,
            quantity,
            existing_spoilage_rate,
            daily_spoilage_rate,
            max_distance_km,
            fixed_transport_charge,
            transport_cost_per_km,
            storage_cost_per_quintal_per_day,
            handling_cost_per_quintal,
            other_costs
        ]

        if not all(isfinite(value) for value in numeric_values):
            raise ValueError("All numeric inputs must be finite.")

        if not (-90 <= latitude <= 90 and -180 <= longitude <= 180):
            raise ValueError("Invalid map coordinates.")

        if quantity <= 0:
            raise ValueError("Quantity must be greater than zero.")

        if not 0 <= existing_spoilage_rate <= 1:
            raise ValueError("Existing spoilage must be between 0 and 100%.")

        if not 0 <= daily_spoilage_rate <= 1:
            raise ValueError("Daily spoilage must be between 0 and 100%.")

        if not 0 <= max_storage_days <= 7:
            raise ValueError("Maximum storage days must be between 0 and 7.")

        if max_distance_km <= 0:
            raise ValueError("Travel distance must be positive.")

        if any(value < 0 for value in [
            fixed_transport_charge,
            transport_cost_per_km,
            storage_cost_per_quintal_per_day,
            handling_cost_per_quintal,
            other_costs
        ]):
            raise ValueError("Expenses cannot be negative.")

        recommendation = run_profit_optimisation(
            crop=crop,
            farmer_district=farmer_district,
            farmer_location=farmer_location,
            farmer_coordinates=(latitude, longitude),
            quantity_quintals=quantity,
            existing_spoilage_rate=existing_spoilage_rate,
            daily_spoilage_rate=daily_spoilage_rate,
            max_storage_days=max_storage_days,
            fixed_transport_charge=fixed_transport_charge,
            transport_cost_per_km=transport_cost_per_km,
            storage_cost_per_quintal_per_day=storage_cost_per_quintal_per_day,
            handling_cost_per_quintal=handling_cost_per_quintal,
            other_costs=other_costs,
            max_distance_km=max_distance_km,
            forecast_steps=7
        )

        print_recommendation(recommendation)

    except ValueError as error:

        print("\nInput or data error:", error)


if __name__ == "__main__":
    main()
