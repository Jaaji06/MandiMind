
# test_recommendation_engine.py

from datetime import date
from math import isclose

from .recommendation_engine import generate_recommendation


# Fixed reference date for reproducible testing
TEST_DATE = date(2026, 12, 14)


MANDIS = [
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
        "latest_date": "2026-12-14",
        "data_source": "LIVE_API"
    }
]


COMMON_PARAMETERS = {
    "quantity_quintals": 100,
    "existing_spoilage_rate": 0.02,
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


def create_forecasts(
    ramanagara_price,
    channapatna_price
):
    """
    Create simulated forecasts for two mandis.
    """

    return {
        ("bengaluru", "ramanagara apmc"): {
            "status": "SUCCESS",
            "selected_model": "TEST_MODEL",
            "calendar_status": "PROVISIONAL",
            "forecast": [
                {
                    "selling_date": "2026-12-16",
                    "predicted_price": ramanagara_price,
                    "storage_days": 2
                }
            ]
        },
        ("bengaluru", "channapatna apmc"): {
            "status": "SUCCESS",
            "selected_model": "TEST_MODEL",
            "calendar_status": "PROVISIONAL",
            "forecast": [
                {
                    "selling_date": "2026-12-16",
                    "predicted_price": channapatna_price,
                    "storage_days": 2
                }
            ]
        }
    }


def print_result(title, result):

    print("\n" + title)
    print("-" * 50)

    print("Status:", result["status"])
    print("Decision:", result["decision"])

    print(
        "Immediate options:",
        result["immediate_options_count"]
    )

    print(
        "Future options:",
        result["future_options_count"]
    )

    best = result["best_selling_option"]

    if best:

        print("Best mandi:", best["mandi_name"])
        print("Selling date:", best["selling_date"])
        print("Selling type:", best["selling_type"])
        print("Storage days:", best["storage_days"])

        print(
            "Selling price:",
            best["selling_price_per_quintal"]
        )

        print(
            "Expected net profit:",
            round(best["net_profit"], 2)
        )

    else:
        print("No profitable recommendation available")

    print(
        "Benefit of waiting:",
        result["benefit_of_waiting"]
    )

    for warning in result["warnings"]:
        print("Warning:", warning)


def main():

    print("\nCOMBINED RECOMMENDATION ENGINE TEST")
    print("====================================")
    print("SIMULATED MARKET DATA AND FORECASTS")
    print("Reference date:", TEST_DATE)

    # --------------------------------------
    # TEST 1: Immediate selling is better
    # --------------------------------------

    result = generate_recommendation(
        mandis=MANDIS,
        forecasts_by_mandi=create_forecasts(
            3600,
            3900
        ),
        **COMMON_PARAMETERS
    )

    print_result("TEST 1: Immediate selling wins", result)

    assert result["status"] == "SUCCESS"
    assert result["decision"] == "SELL_NOW"

    assert (
        result["best_selling_option"]["mandi_name"]
        == "Channapatna APMC"
    )

    assert result["benefit_of_waiting"] < 0

    assert result["immediate_options_count"] == 2
    assert result["future_options_count"] == 2

    assert isclose(
        result["best_selling_option"]["net_profit"],
        371133.2,
        abs_tol=0.01
    )

    print("TEST 1 PASSED")

    # --------------------------------------
    # TEST 2: Future selling is better
    # --------------------------------------

    result = generate_recommendation(
        mandis=MANDIS,
        forecasts_by_mandi=create_forecasts(
            4100,
            4500
        ),
        **COMMON_PARAMETERS
    )

    print_result("TEST 2: Future selling wins", result)

    assert result["status"] == "SUCCESS"
    assert result["decision"] == "WAIT_AND_SELL"

    assert (
        result["best_selling_option"]["mandi_name"]
        == "Channapatna APMC"
    )

    assert result["benefit_of_waiting"] > 0

    assert (
        result["best_selling_option"]["storage_days"]
        == 2
    )

    expected_quantity = 100 * 0.98 ** 3

    expected_profit = (
        expected_quantity * 4500 - 1866.8
    )

    assert isclose(
        result["best_selling_option"]["net_profit"],
        expected_profit,
        abs_tol=0.01
    )

    print("TEST 2 PASSED")

    # --------------------------------------
    # TEST 3: Forecasts are stale
    # --------------------------------------

    stale_forecasts = {
        ("bengaluru", "ramanagara apmc"): {
            "status": "NON_ACTIONABLE",
            "forecast": [],
            "warning": "Historical data is stale."
        },
        ("bengaluru", "channapatna apmc"): {
            "status": "NON_ACTIONABLE",
            "forecast": [],
            "warning": "Historical data is stale."
        }
    }

    result = generate_recommendation(
        mandis=MANDIS,
        forecasts_by_mandi=stale_forecasts,
        **COMMON_PARAMETERS
    )

    print_result("TEST 3: Stale forecasts", result)

    assert result["decision"] == "SELL_NOW"
    assert result["future_options_count"] == 0
    assert result["best_future_option"] is None
    assert result["benefit_of_waiting"] is None

    print("TEST 3 PASSED")

    # --------------------------------------
    # TEST 4: Current prices unavailable
    # --------------------------------------

    historical_mandis = [
        {
            **mandi,
            "data_source": "HISTORICAL_FALLBACK",
            "latest_date": "2026-11-21"
        }
        for mandi in MANDIS
    ]

    result = generate_recommendation(
        mandis=historical_mandis,
        forecasts_by_mandi=create_forecasts(
            4100,
            4500
        ),
        **COMMON_PARAMETERS
    )

    print_result(
        "TEST 4: Current prices unavailable",
        result
    )

    assert result["decision"] == "WAIT_AND_SELL"
    assert result["immediate_options_count"] == 0
    assert result["best_immediate_option"] is None
    assert result["benefit_of_waiting"] is None

    print("TEST 4 PASSED")

    # --------------------------------------
    # TEST 5: Both sources unreliable
    # --------------------------------------

    result = generate_recommendation(
        mandis=historical_mandis,
        forecasts_by_mandi=stale_forecasts,
        **COMMON_PARAMETERS
    )

    print_result(
        "TEST 5: Both sources unreliable",
        result
    )

    assert (
        result["status"]
        == "NO_ELIGIBLE_SELLING_OPTIONS"
    )

    assert (
        result["decision"]
        == "INSUFFICIENT_DATA_OR_ELIGIBILITY"
    )

    assert result["best_selling_option"] is None
    assert result["total_evaluated_options"] == 0

    print("TEST 5 PASSED")

    # --------------------------------------
    # TEST 6: All options result in loss
    # --------------------------------------

    result = generate_recommendation(
        mandis=MANDIS,
        forecasts_by_mandi=create_forecasts(
            4100,
            4500
        ),
        **{
            **COMMON_PARAMETERS,
            "other_costs": 1000000
        }
    )

    print_result("TEST 6: All options in loss", result)

    assert (
        result["status"]
        == "NO_PROFITABLE_SELLING_OPTIONS"
    )

    assert result["decision"] == "NO_PROFITABLE_OPTION"
    assert result["best_selling_option"] is None

    assert all(
        option["net_profit"] <= 0
        for option in result["ranked_selling_options"]
    )

    print("TEST 6 PASSED")

    # --------------------------------------
    # TEST 7: Zero storage capacity
    # --------------------------------------

    result = generate_recommendation(
        mandis=MANDIS,
        forecasts_by_mandi=create_forecasts(
            5000,
            6000
        ),
        **{
            **COMMON_PARAMETERS,
            "max_storage_days": 0
        }
    )

    print_result("TEST 7: Zero storage capacity", result)

    assert result["decision"] == "SELL_NOW"
    assert result["future_options_count"] == 0

    print("TEST 7 PASSED")

    # --------------------------------------
    # TEST 8: Equal expected net profits
    # --------------------------------------

    result = generate_recommendation(
        mandis=MANDIS,
        forecasts_by_mandi=create_forecasts(
            3600,
            3800
        ),
        **{
            **COMMON_PARAMETERS,
            "daily_spoilage_rate": 0,
            "storage_cost_per_quintal_per_day": 0
        }
    )

    print_result("TEST 8: Equal expected profits", result)

    assert result["decision"] == "SELL_NOW"

    assert isclose(
        result["benefit_of_waiting"],
        0,
        abs_tol=0.01
    )

    assert (
        result["best_selling_option"]["storage_days"]
        == 0
    )

    print("TEST 8 PASSED")

    print("\n====================================")
    print("ALL 8 RECOMMENDATION TESTS PASSED")
    print("====================================")


if __name__ == "__main__":
    main()
