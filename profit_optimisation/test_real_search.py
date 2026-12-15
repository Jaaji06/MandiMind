
# test_real_search.py

from .search_orchestrator import (
    run_intelligent_mandi_search
)


def main():

    print("\nMANDIMIND REAL-DATA SEARCH TEST")
    print("================================")
    print("Using actual market intelligence data")
    print("Using verified mandi coordinates")
    print("Using OSRM road distances")
    print("Using Member 2's forecasting agent")
    print("Using actual mandi operating calendar")

    result = run_intelligent_mandi_search(

        crop="Tomato",

        farmer_district="Ramanagara",

        farmer_location="Ramanagara",

        farmer_coordinates=(
            12.71690691108802,
            77.27503406080739
        ),

        quantity_quintals=100,

        existing_spoilage_rate=0.02,

        daily_spoilage_rate=0.02,

        max_storage_days=7,

        fixed_transport_charge=500,

        transport_cost_per_km=15,

        storage_cost_per_quintal_per_day=3,

        handling_cost_per_quintal=5,

        other_costs=100,

        max_distance_km=50,

        forecast_steps=7
    )

    print("\nFINAL RECOMMENDATION")
    print("====================")

    print("Status:", result["status"])

    print("Decision:", result["decision"])

    print("Reference date:", result["reference_date"])

    print("Explanation:", result["explanation"])

    print("Search phase:", result["search_phase"])

    print("Search expanded:", result["search_expanded"])

    print(
        "Total crop-specific mandis:",
        result["total_crop_candidates"]
    )

    print(
        "Total evaluated selling options:",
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

    print("\nPRIMARY SEARCH")
    print("==============")

    print(
        "Districts:",
        result["primary_districts"]
    )

    for key, value in result[
        "primary_search_statistics"
    ].items():

        print(f"{key}: {value}")

    print("\nEXPANSION SEARCH")
    print("================")

    print(
        "Districts:",
        result["expansion_districts"]
    )

    expansion_stats = result[
        "expansion_search_statistics"
    ]

    if expansion_stats:

        for key, value in expansion_stats.items():

            print(f"{key}: {value}")

    else:

        print("Expansion search was not required.")

    print("\nBEST SELLING OPTION")
    print("===================")

    best = result.get("best_selling_option")

    if best:

        for key, value in best.items():

            print(f"{key}: {value}")

    else:

        print("No reliable profitable selling option found.")

    print("\nRANKED SELLING OPTIONS")
    print("======================")

    for index, option in enumerate(
        result["ranked_selling_options"],
        start=1
    ):

        print(f"\nRank {index}")

        for key, value in option.items():

            print(f"{key}: {value}")

    print("\nEXCLUDED OPTIONS")
    print("================")

    for index, option in enumerate(
        result["excluded_options"],
        start=1
    ):

        print(f"\nExclusion {index}")

        for key, value in option.items():

            print(f"{key}: {value}")

    print("\nRISK ASSESSMENT SUMMARY")
    print("=======================")

    print(
        "Risk assessed mandis:",
        result.get("risk_assessed_mandis_count", 0)
    )

    print(
        "Risk unavailable mandis:",
        result.get("risk_unavailable_mandis_count", 0)
    )

    print(
        "Lower-risk alternative:",
        result.get("best_lower_risk_option")
    )

    print(
        "Profit tradeoff for lower risk:",
        result.get("profit_tradeoff_for_lower_risk")
    )

    print("\nWARNINGS")
    print("========")

    for warning in result.get("warnings", []):

        print("-", warning)

    print("\nREAL-DATA SEARCH TEST COMPLETED")


if __name__ == "__main__":
    main()
