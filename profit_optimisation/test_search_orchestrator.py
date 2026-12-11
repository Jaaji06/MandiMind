
# test_search_orchestrator.py

from datetime import date
from unittest.mock import patch

import pandas as pd

from . import search_orchestrator as orchestrator


TEST_DATE = date(2026, 12, 14)

FARMER_COORDINATES = (
    12.71690691108802,
    77.27503406080739
)

PARAMETERS = {
    "crop": "Tomato",
    "farmer_district": "Ramanagara",
    "farmer_location": "Ramanagara",
    "farmer_coordinates": FARMER_COORDINATES,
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
    "forecast_steps": 7
}


def create_mandis(
    primary_price=3600,
    expansion_price=4000,
    primary_source="LIVE_API",
    expansion_source="LIVE_API"
):

    return [
        {
            "mandi_name": "Ramanagara APMC",
            "district": "Bengaluru",
            "current_modal_price": primary_price,
            "latest_date": TEST_DATE.isoformat(),
            "data_source": primary_source
        },
        {
            "mandi_name": "Belagavi APMC",
            "district": "Belagavi",
            "current_modal_price": expansion_price,
            "latest_date": TEST_DATE.isoformat(),
            "data_source": expansion_source
        }
    ]


def mock_prefilter(
    mandis,
    farmer_coordinates,
    max_distance_km
):
    # Simulate candidates passing preliminary filtering

    return {
        "eligible_mandis": mandis.copy(),
        "excluded_mandis": [],
        "total_candidates": len(mandis),
        "eligible_count": len(mandis),
        "excluded_count": 0
    }


def mock_forecast(crop, mandi_name, steps=7):

    return {
        "status": "NON_ACTIONABLE",
        "mandi_name": mandi_name,
        "forecast": [],
        "warning": "Simulated stale forecast"
    }


def mock_risk(crop, recommendation):

    return recommendation


def run_test_search(
    mandis,
    primary_distance=1.3,
    expansion_distance=25,
    forecast_fetcher=mock_forecast
):

    routing_calls = []

    def mock_distances(
        mandis,
        farmer_location,
        farmer_coordinates
    ):

        rows = []

        for mandi in mandis:

            mandi_name = mandi["mandi_name"]

            routing_calls.append(mandi_name)

            if mandi_name == "Ramanagara APMC":

                distance = primary_distance

            else:

                distance = expansion_distance

            rows.append({
                "mandi_name": mandi_name,
                "district": mandi["district"],
                "road_distance_km": distance,
                "status": "SUCCESS",
                "error": None
            })

        return pd.DataFrame(rows)

    with (
        patch.object(
            orchestrator,
            "get_all_crop_mandis",
            return_value=mandis
        ),
        patch.object(
            orchestrator,
            "prefilter_mandi_candidates",
            side_effect=mock_prefilter
        ),
        patch.object(
            orchestrator,
            "calculate_distances_for_mandis",
            side_effect=mock_distances
        ),
        patch.object(
            orchestrator,
            "fetch_mandi_forecast",
            side_effect=forecast_fetcher
        ),
        patch.object(
            orchestrator,
            "attach_risk_assessments",
            side_effect=mock_risk
        ),
        patch(
            "profit_optimisation.decision_engine.is_mandi_operating_day",
            return_value=True
        ),
        patch.object(
            orchestrator,
            "date"
        ) as mock_date
    ):

        mock_date.today.return_value = TEST_DATE

        result = orchestrator.run_intelligent_mandi_search(
            **PARAMETERS
        )

    return result, routing_calls



def print_result(result, routing_calls):

    print("Status:", result["status"])
    print("Decision:", result["decision"])
    print("Search phase:", result["search_phase"])
    print("Search expanded:", result["search_expanded"])
    print("Routing calls:", routing_calls)

    best = result.get("best_selling_option")

    if best:

        print("Best mandi:", best["mandi_name"])

        print(
            "Expected net profit:",
            round(best["net_profit"], 2)
        )

    else:

        print("Best mandi: None")

    # Diagnostic information
    print("\nExcluded options:")

    for option in result.get("excluded_options", []):
        print(option)

    print("\nPrimary search statistics:")
    print(result.get("primary_search_statistics"))

    print("\nExpansion search statistics:")
    print(result.get("expansion_search_statistics"))

    print("\nWarnings:")

    for warning in result.get("warnings", []):
        print(warning)



def main():

    print("\nSEARCH ORCHESTRATOR TEST")
    print("==========================")
    print("SIMULATED DATA ONLY")
    print("No real API requests are made.")

    # ----------------------------------
    # TEST 1: Primary search succeeds
    # ----------------------------------

    print("\nTEST 1: Profitable primary mandi")
    print("--------------------------------")

    result, calls = run_test_search(
        create_mandis()
    )

    print_result(result, calls)

    assert result["status"] == "SUCCESS"
    assert result["search_expanded"] is False
    assert result["search_phase"] == "PRIMARY"

    assert (
        result["best_selling_option"]["mandi_name"]
        == "Ramanagara APMC"
    )

    assert calls == ["Ramanagara APMC"]

    assert result["expansion_search_statistics"] is None

    print("TEST 1 PASSED")

    # ----------------------------------
    # TEST 2: Primary price unavailable
    # ----------------------------------

    print("\nTEST 2: Expand due to unreliable price")
    print("-------------------------------------")

    result, calls = run_test_search(
        create_mandis(
            primary_source="HISTORICAL_FALLBACK"
        )
    )

    print_result(result, calls)

    assert result["status"] == "SUCCESS"
    assert result["search_expanded"] is True
    assert result["search_phase"] == "EXPANDED"

    assert (
        result["best_selling_option"]["mandi_name"]
        == "Belagavi APMC"
    )

    assert calls == [
        "Ramanagara APMC",
        "Belagavi APMC"
    ]

    print("TEST 2 PASSED")

    # ----------------------------------
    # TEST 3: Primary mandi unprofitable
    # ----------------------------------

    print("\nTEST 3: Expand due to negative profit")
    print("-------------------------------------")

    result, calls = run_test_search(
        create_mandis(primary_price=1)
    )

    print_result(result, calls)

    assert result["search_expanded"] is True
    assert result["status"] == "SUCCESS"

    assert (
        result["best_selling_option"]["mandi_name"]
        == "Belagavi APMC"
    )

    print("TEST 3 PASSED")

    # ----------------------------------
    # TEST 4: Strict road-distance limit
    # ----------------------------------

    print("\nTEST 4: Expansion mandi too far")
    print("-------------------------------")

    result, calls = run_test_search(
        create_mandis(
            primary_source="HISTORICAL_FALLBACK"
        ),
        expansion_distance=65
    )

    print_result(result, calls)

    assert result["search_expanded"] is True

    assert (
        result["status"]
        == "NO_ELIGIBLE_SELLING_OPTIONS"
    )

    assert result["best_selling_option"] is None

    assert (
        result["expansion_search_statistics"]
        ["road_eligible"] == 0
    )

    assert (
        result["expansion_search_statistics"]
        ["forecast_requests"] == 0
    )

    assert any(
        "Road distance exceeds" in option.get(
            "reason", ""
        )
        for option in result["excluded_options"]
    )

    print("TEST 4 PASSED")

    # ----------------------------------
    # TEST 5: All prices unreliable
    # ----------------------------------

    print("\nTEST 5: All prices unreliable")
    print("-----------------------------")

    result, calls = run_test_search(
        create_mandis(
            primary_source="HISTORICAL_FALLBACK",
            expansion_source="HISTORICAL_FALLBACK"
        )
    )

    print_result(result, calls)

    assert result["search_expanded"] is True

    assert (
        result["status"]
        == "NO_ELIGIBLE_SELLING_OPTIONS"
    )

    assert result["best_selling_option"] is None

    print("TEST 5 PASSED")

    # ----------------------------------
    # TEST 6: Empty candidate list
    # ----------------------------------

    print("\nTEST 6: No crop-specific mandis")
    print("-------------------------------")

    result, calls = run_test_search([])

    print_result(result, calls)

    assert result["total_crop_candidates"] == 0
    assert result["search_expanded"] is False
    assert result["best_selling_option"] is None
    assert calls == []

    assert (
        result["status"]
        == "NO_ELIGIBLE_SELLING_OPTIONS"
    )

    print("TEST 6 PASSED")

    

    # TEST 7: Profitable future selling

    print("\nTEST 7: Profitable future selling")
    print("--------------------------------")

    def actionable_forecast(crop, mandi_name, steps=7):

        return {
            "status": "SUCCESS",
            "mandi_name": mandi_name,
            "selected_model": "TEST_MODEL",
            "data_status": "RECENT",
            "calendar_status": "PROVISIONAL",
            "warning": "Simulated forecast",
            "forecast": [
                {
                    "selling_date": "2026-12-16",
                    "predicted_price": 4500.0,
                    "storage_days": 2,
                    "date_is_estimated": True
                }
            ]
        }

    result, calls = run_test_search(
        create_mandis(),
        forecast_fetcher=actionable_forecast
    )

    print_result(result, calls)

    assert result["status"] == "SUCCESS"
    assert result["decision"] == "WAIT_AND_SELL"
    assert result["search_expanded"] is False

    best = result["best_selling_option"]

    assert best["mandi_name"] == "Ramanagara APMC"
    assert best["selling_date"] == "2026-12-16"
    assert best["storage_days"] == 2

    assert result["benefit_of_waiting"] > 0

    print(
        "Benefit of waiting:",
        result["benefit_of_waiting"]
    )

    print("TEST 7 PASSED")

    print("ALL 7 SEARCH ORCHESTRATOR TESTS PASSED")

if __name__ == "__main__":
    main()
