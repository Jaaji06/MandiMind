
# test_current_price_optimizer.py

from datetime import date
from math import isclose

from .current_price_optimizer import (
    evaluate_immediate_selling
)


# Fixed date for reproducible testing
TEST_DATE = date(2026, 12, 14)


mandis = [
    {
        "mandi_name": "Ramanagara APMC",
        "district": "Bengaluru",
        "road_distance_km": 1.3,
        "current_modal_price": 3600,
        "latest_date": "2026-12-14",
        "data_source": "LIVE_API"
    },
    {
        "mandi_name": "Channapatna APMC",
        "district": "Bengaluru",
        "road_distance_km": 11.12,
        "current_modal_price": 3800,
        "latest_date": "14/12/2026",
        "data_source": "LIVE_API"
    },
    {
        "mandi_name": "Kanakapura APMC",
        "district": "Bengaluru",
        "road_distance_km": 26.75,
        "current_modal_price": 4500,
        "latest_date": "2026-11-21",
        "data_source": "HISTORICAL_FALLBACK"
    },
    {
        "mandi_name": "Kolar APMC",
        "district": "Kolar",
        "road_distance_km": 40,
        "current_modal_price": 5000,
        "latest_date": "2026-12-10",
        "data_source": "LIVE_API"
    },
    {
        "mandi_name": "Yeshwanthpur APMC",
        "district": "Bengaluru",
        "road_distance_km": 51.59,
        "current_modal_price": 5500,
        "latest_date": "2026-12-14",
        "data_source": "LIVE_API"
    },
    {
        "mandi_name": "Hoskote APMC",
        "district": "Bengaluru",
        "road_distance_km": 45,
        "current_modal_price": -500,
        "latest_date": "2026-12-14",
        "data_source": "LIVE_API"
    }
]


COMMON_PARAMETERS = {
    "quantity_quintals": 100,
    "existing_spoilage_rate": 0.02,
    "fixed_transport_charge": 500,
    "transport_cost_per_km": 15,
    "handling_cost_per_quintal": 5,
    "other_costs": 100,
    "max_distance_km": 50,
    "as_of_date": TEST_DATE
}


def main():

    result = evaluate_immediate_selling(
        mandis=mandis,
        **COMMON_PARAMETERS
    )

    print("\nIMMEDIATE SELLING OPTIMISATION TEST")
    print("-----------------------------------")
    print("SIMULATED MARKET DATA ONLY")
    print("Reference date:", TEST_DATE)
    print("Status:", result["status"])

    best = result["best_selling_option"]

    if best:

        print("\nBEST IMMEDIATE SELLING OPTION")
        print("-----------------------------")

        print("Mandi:", best["mandi_name"])
        print("District:", best["district"])
        print("Selling date:", best["selling_date"])
        print("Storage days:", best["storage_days"])
        print("Distance:", best["road_distance_km"], "km")
        print("Selling type:", best["selling_type"])

        print(
            "Selling price:",
            best["selling_price_per_quintal"]
        )

        print(
            "Saleable quantity:",
            round(best["saleable_quantity"], 2),
            "quintals"
        )

        print(
            "Total revenue:",
            round(best["total_revenue"], 2)
        )

        print(
            "Total expenses:",
            round(best["total_expenses"], 2)
        )

        print(
            "Expected net profit:",
            round(best["net_profit"], 2)
        )

    print("\nRANKED IMMEDIATE SELLING OPTIONS")
    print("--------------------------------")

    ranked = result["ranked_selling_options"]

    for index, option in enumerate(ranked, start=1):

        print(
            index,
            option["mandi_name"],
            "| Price:", option["selling_price_per_quintal"],
            "| Profit:", round(option["net_profit"], 2)
        )

    print("\nEXCLUDED OPTIONS")
    print("-----------------")

    for option in result["excluded_options"]:
        print(option)

    # Automated checks

    assert result["status"] == "SUCCESS"
    assert best is not None
    assert len(ranked) == 2

    assert best["mandi_name"] == "Channapatna APMC"

    assert isclose(
        best["saleable_quantity"],
        98.0,
        abs_tol=0.01
    )

    assert isclose(
        best["total_expenses"],
        1266.8,
        abs_tol=0.01
    )

    assert isclose(
        best["net_profit"],
        371133.2,
        abs_tol=0.01
    )

    assert all(
        option["storage_days"] == 0
        for option in ranked
    )

    assert all(
        option["selling_type"] == "IMMEDIATE"
        for option in ranked
    )

    assert all(
        option["data_source"] == "LIVE_API"
        for option in ranked
    )

    assert len(result["excluded_options"]) == 4

    print("\nALL AUTOMATED CHECKS PASSED")


def test_edge_cases():

    print("\nIMMEDIATE SELLING EDGE CASES")
    print("----------------------------")

    # Test 1: No reliable current prices
    result = evaluate_immediate_selling(
        mandis=[mandis[2], mandis[3]],
        **COMMON_PARAMETERS
    )

    assert result["status"] == "NO_ELIGIBLE_SELLING_OPTIONS"
    assert result["best_selling_option"] is None

    print("Test 1: No reliable current prices - PASSED")

    # Test 2: All options result in loss
    result = evaluate_immediate_selling(
        mandis=mandis,
        **{
            **COMMON_PARAMETERS,
            "other_costs": 1000000
        }
    )

    assert result["status"] == "NO_PROFITABLE_SELLING_OPTIONS"
    assert result["best_selling_option"] is None
    assert len(result["ranked_selling_options"]) > 0

    assert all(
        option["net_profit"] <= 0
        for option in result["ranked_selling_options"]
    )

    print("Test 2: All options result in loss - PASSED")

    # Test 3: Empty mandi list
    result = evaluate_immediate_selling(
        mandis=[],
        **COMMON_PARAMETERS
    )

    assert result["status"] == "NO_ELIGIBLE_SELLING_OPTIONS"
    assert result["best_selling_option"] is None

    print("Test 3: Empty mandi list - PASSED")

    print("\nALL EDGE CASE TESTS PASSED")


if __name__ == "__main__":
    main()
    test_edge_cases()
