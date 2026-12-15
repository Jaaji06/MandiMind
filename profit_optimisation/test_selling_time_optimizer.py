
# test_selling_time_optimizer.py

from datetime import date

from .selling_time_optimizer import evaluate_selling_options


# Fixed reference date for reproducible testing
TEST_DATE = date(2026, 12, 11)


# Sample mandi data
mandis = [
    {
        "mandi_name": "Ramanagara APMC",
        "district": "Bengaluru",
        "road_distance_km": 1.3,
        "current_modal_price": 3600,
        "data_source": "TEST"
    },
    {
        "mandi_name": "Channapatna APMC",
        "district": "Bengaluru",
        "road_distance_km": 11.12,
        "current_modal_price": 3800,
        "data_source": "TEST"
    },
    {
        "mandi_name": "Yeshwanthpur APMC",
        "district": "Bengaluru",
        "road_distance_km": 51.59,
        "current_modal_price": 4500,
        "data_source": "TEST"
    },
    {
        "mandi_name": "Kolar APMC",
        "district": "Kolar",
        "road_distance_km": None,
        "current_modal_price": 5000,
        "data_source": "TEST"
    },
    {
        "mandi_name": "Kanakapura APMC",
        "district": "Bengaluru",
        "road_distance_km": 26.75,
        "current_modal_price": 3900,
        "data_source": "TEST"
    }
]


# Simulated forecasts -- NOT real market predictions
forecasts_by_mandi = {

    ("bengaluru", "ramanagara apmc"): {
        "status": "SUCCESS",
        "selected_model": "TEST_MODEL",
        "calendar_status": "PROVISIONAL",
        "forecast": [
            {
                "selling_date": "2026-12-14",
                "predicted_price": 3600
            },
            {
                "selling_date": "2026-12-15",
                "predicted_price": 3900
            },
            {
                "selling_date": "2026-12-16",
                "predicted_price": 4100
            },
            {
                "selling_date": "2026-12-21",
                "predicted_price": 5500
            }
        ]
    },

    ("bengaluru", "channapatna apmc"): {
        "status": "SUCCESS",
        "selected_model": "TEST_MODEL",
        "calendar_status": "PROVISIONAL",
        "forecast": [
            {
                "selling_date": "2026-12-14",
                "predicted_price": 3800
            },
            {
                "selling_date": "2026-12-15",
                "predicted_price": 4000
            },
            {
                "selling_date": "2026-12-16",
                "predicted_price": 4200
            }
        ]
    },

    ("bengaluru", "yeshwanthpur apmc"): {
        "status": "SUCCESS",
        "selected_model": "TEST_MODEL",
        "forecast": [
            {
                "selling_date": "2026-12-14",
                "predicted_price": 5000
            }
        ]
    },

    ("bengaluru", "kanakapura apmc"): {
        "status": "NON_ACTIONABLE",
        "forecast": [],
        "warning": "Historical data is stale."
    }
}


def main():

    result = evaluate_selling_options(
        mandis=mandis,
        forecasts_by_mandi=forecasts_by_mandi,
        quantity_quintals=100,
        daily_spoilage_rate=0.02,
        max_storage_days=7,
        fixed_transport_charge=500,
        transport_cost_per_km=15,
        storage_cost_per_quintal_per_day=3,
        handling_cost_per_quintal=5,
        other_costs=100,
        max_distance_km=50,
        as_of_date=TEST_DATE
    )

    print("\nSELLING TIME OPTIMISATION TEST")
    print("--------------------------------")
    print("SIMULATED FORECASTS ONLY")
    print("Reference date:", TEST_DATE)
    print("Status:", result["status"])

    best = result["best_selling_option"]

    if best:

        print("\nBEST SELLING OPTION")
        print("-------------------")

        print("Mandi:", best["mandi_name"])
        print("District:", best["district"])
        print("Selling date:", best["selling_date"])
        print("Storage days:", best["storage_days"])
        print("Distance:", best["road_distance_km"], "km")

        print(
            "Predicted price:",
            best["selling_price_per_quintal"]
        )

        print(
            "Cumulative spoilage:",
            round(best["cumulative_spoilage_rate"] * 100, 2),
            "%"
        )

        print(
            "Saleable quantity:",
            round(best["saleable_quantity"], 2),
            "quintals"
        )

        print(
            "Total expenses:",
            round(best["total_expenses"], 2)
        )

        print(
            "Expected net profit:",
            round(best["net_profit"], 2)
        )

    print("\nRANKED SELLING OPTIONS")
    print("----------------------")

    for index, option in enumerate(
        result["ranked_selling_options"],
        start=1
    ):
        print(
            index,
            option["mandi_name"],
            "| Date:", option["selling_date"],
            "| Storage:", option["storage_days"], "days",
            "| Price:", option["selling_price_per_quintal"],
            "| Profit:", round(option["net_profit"], 2)
        )

    print("\nEXCLUDED OPTIONS")
    print("-----------------")

    for option in result["excluded_options"]:
        print(option)

    # Automated validation
    ranked = result["ranked_selling_options"]

    assert result["status"] == "SUCCESS"
    assert best is not None

    assert all(
        0 <= option["road_distance_km"] <= 50
        for option in ranked
    )

    assert all(
        0 < option["storage_days"] <= 7
        for option in ranked
    )

    assert all(
        option["mandi_name"] in [
            "Ramanagara APMC",
            "Channapatna APMC"
        ]
        for option in ranked
    )

    assert all(
        ranked[i]["net_profit"] >= ranked[i + 1]["net_profit"]
        for i in range(len(ranked) - 1)
    )

    assert best["net_profit"] == ranked[0]["net_profit"]

    print("\nALL AUTOMATED CHECKS PASSED")



def test_edge_cases():

    common_parameters = {
        "quantity_quintals": 100,
        "daily_spoilage_rate": 0.02,
        "max_storage_days": 7,
        "fixed_transport_charge": 500,
        "transport_cost_per_km": 15,
        "storage_cost_per_quintal_per_day": 3,
        "handling_cost_per_quintal": 5,
        "other_costs": 100,
        "max_distance_km": 50,
        "as_of_date": TEST_DATE
    }

    print("\nEDGE CASE TESTING")
    print("-----------------")

    # Test 1: No actionable forecasts
    result = evaluate_selling_options(
        mandis=mandis,
        forecasts_by_mandi={},
        **common_parameters
    )

    assert result["status"] == "NO_ELIGIBLE_SELLING_OPTIONS"
    assert result["best_selling_option"] is None

    print("Test 1: No actionable forecasts - PASSED")

    # Test 2: All mandis outside travel limit
    result = evaluate_selling_options(
        mandis=mandis,
        forecasts_by_mandi=forecasts_by_mandi,
        **{
            **common_parameters,
            "max_distance_km": 1
        }
    )

    assert result["status"] == "NO_ELIGIBLE_SELLING_OPTIONS"
    assert result["best_selling_option"] is None

    print("Test 2: All mandis outside distance limit - PASSED")

    # Test 3: No storage permitted
    result = evaluate_selling_options(
        mandis=mandis,
        forecasts_by_mandi=forecasts_by_mandi,
        **{
            **common_parameters,
            "max_storage_days": 0
        }
    )

    assert result["status"] == "NO_ELIGIBLE_SELLING_OPTIONS"
    assert result["best_selling_option"] is None

    print("Test 3: Zero storage duration - PASSED")

    # Test 4: All selling options result in loss
    result = evaluate_selling_options(
        mandis=mandis,
        forecasts_by_mandi=forecasts_by_mandi,
        **{
            **common_parameters,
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

    print("Test 4: All selling options result in loss - PASSED")

    # Test 5: Empty mandi list
    result = evaluate_selling_options(
        mandis=[],
        forecasts_by_mandi=forecasts_by_mandi,
        **common_parameters
    )

    assert result["status"] == "NO_ELIGIBLE_SELLING_OPTIONS"
    assert result["best_selling_option"] is None

    print("Test 5: Empty mandi list - PASSED")

    print("\nALL EDGE CASE TESTS PASSED")


def test_existing_spoilage():

    from math import isclose

    print("\nEXISTING SPOILAGE INTEGRATION TEST")
    print("-----------------------------------")

    result = evaluate_selling_options(
        mandis=mandis,
        forecasts_by_mandi=forecasts_by_mandi,
        quantity_quintals=100,
        daily_spoilage_rate=0.02,
        existing_spoilage_rate=0.02,
        max_storage_days=7,
        fixed_transport_charge=500,
        transport_cost_per_km=15,
        storage_cost_per_quintal_per_day=3,
        handling_cost_per_quintal=5,
        other_costs=100,
        max_distance_km=50,
        as_of_date=TEST_DATE
    )

    best = result["best_selling_option"]

    assert result["status"] == "SUCCESS"
    assert best is not None

    print("Best mandi:", best["mandi_name"])
    print("Selling date:", best["selling_date"])
    print("Storage days:", best["storage_days"])
    print("Selling type:", best["selling_type"])

    print(
        "Existing spoilage:",
        best["existing_spoilage_rate"] * 100,
        "%"
    )

    print(
        "Total spoilage:",
        round(best["cumulative_spoilage_rate"] * 100, 2),
        "%"
    )

    print(
        "Saleable quantity:",
        round(best["saleable_quantity"], 2),
        "quintals"
    )

    print(
        "Total expenses:",
        round(best["total_expenses"], 2)
    )

    print(
        "Expected net profit:",
        round(best["net_profit"], 2)
    )

    assert best["mandi_name"] == "Channapatna APMC"
    assert best["storage_days"] == 5
    assert best["selling_type"] == "FUTURE"

    expected_quantity = 100 * 0.98 ** 6

    expected_profit = (
        expected_quantity * 4200 - 2766.8
    )

    assert isclose(
        best["saleable_quantity"],
        expected_quantity,
        abs_tol=0.01
    )

    assert isclose(
        best["net_profit"],
        expected_profit,
        abs_tol=0.01
    )

    print("\nEXISTING SPOILAGE INTEGRATION TEST PASSED")


if __name__ == "__main__":
    main()
    test_edge_cases()
    test_existing_spoilage()

