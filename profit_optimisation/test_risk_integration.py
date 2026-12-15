
# test_risk_integration.py

from copy import deepcopy
from math import isclose

from .recommendation_engine import generate_recommendation
from .risk_integration import attach_risk_assessments

from .test_recommendation_engine import (
    MANDIS,
    COMMON_PARAMETERS,
    create_forecasts
)


def main():

    print("\nRISK INTEGRATION TEST")
    print("======================")
    print("SIMULATED MARKET AND RISK DATA ONLY")

    # Generate a recommendation using test forecasts
    recommendation = generate_recommendation(
        mandis=MANDIS,
        forecasts_by_mandi=create_forecasts(
            4100,
            4500
        ),
        **COMMON_PARAMETERS
    )

    original_recommendation = deepcopy(
        recommendation
    )

    risk_calls = []

    # Simulated Member 2 risk assessment
    def mock_risk_fetcher(crop, mandi_name):

        risk_calls.append(mandi_name)

        if mandi_name == "Channapatna APMC":

            return {
                "status": "SUCCESS",
                "price_risk": "HIGH",
                "data_risk": "MEDIUM",
                "forecast_risk": "GOOD",
                "overall_risk": "HIGH",
                "trend": "STABLE",
                "warning_flags": [
                    "High historical price volatility."
                ]
            }

        return {
            "status": "SUCCESS",
            "price_risk": "LOW",
            "data_risk": "LOW",
            "forecast_risk": "GOOD",
            "overall_risk": "LOW",
            "trend": "STABLE",
            "warning_flags": []
        }

    result = attach_risk_assessments(
        crop="Tomato",
        recommendation=recommendation,
        risk_fetcher=mock_risk_fetcher
    )

    best = result["best_selling_option"]

    alternative = result[
        "best_lower_risk_option"
    ]

    # ----------------------------------
    # TEST 1: High-risk best option
    # ----------------------------------

    print("\nTEST 1: High-risk recommendation")
    print("--------------------------------")

    assert result["status"] == "SUCCESS"
    assert result["decision"] == "WAIT_AND_SELL"

    assert best["mandi_name"] == "Channapatna APMC"

    assert (
        best["risk_assessment"]["overall_risk"]
        == "HIGH"
    )

    assert isclose(
        best["net_profit"],
        recommendation["best_selling_option"]["net_profit"],
        abs_tol=0.01
    )

    assert any(
        "high overall market risk" in warning.lower()
        for warning in result["warnings"]
    )

    print("Best mandi:", best["mandi_name"])
    print("Selling date:", best["selling_date"])

    print(
        "Expected net profit:",
        round(best["net_profit"], 2)
    )

    print(
        "Overall risk:",
        best["risk_assessment"]["overall_risk"]
    )

    for warning in result["warnings"]:
        print("Warning:", warning)

    print("TEST 1 PASSED")

    # ----------------------------------
    # TEST 2: Lower-risk alternative
    # ----------------------------------

    print("\nTEST 2: Lower-risk alternative")
    print("------------------------------")

    assert alternative is not None

    assert (
        alternative["mandi_name"]
        == "Ramanagara APMC"
    )

    assert (
        alternative["risk_assessment"]["overall_risk"]
        == "LOW"
    )

    assert alternative["net_profit"] > 0

    expected_tradeoff = round(
        best["net_profit"]
        - alternative["net_profit"],
        2
    )

    assert isclose(
        result["profit_tradeoff_for_lower_risk"],
        expected_tradeoff,
        abs_tol=0.01
    )

    print(
        "Alternative mandi:",
        alternative["mandi_name"]
    )

    print(
        "Selling date:",
        alternative["selling_date"]
    )

    print(
        "Expected net profit:",
        round(alternative["net_profit"], 2)
    )

    print(
        "Overall risk:",
        alternative["risk_assessment"]["overall_risk"]
    )

    print(
        "Profit trade-off:",
        result["profit_tradeoff_for_lower_risk"]
    )

    print("TEST 2 PASSED")

    # ----------------------------------
    # TEST 3: Avoid duplicate risk calls
    # ----------------------------------

    print("\nTEST 3: Risk caching")
    print("--------------------")

    assert len(risk_calls) == 2

    assert risk_calls.count(
        "Channapatna APMC"
    ) == 1

    assert risk_calls.count(
        "Ramanagara APMC"
    ) == 1

    assert result["risk_assessed_mandis_count"] == 2

    assert all(
        "risk_assessment" in option
        for option in result["ranked_selling_options"]
    )

    print(
        "Total selling options:",
        result["total_evaluated_options"]
    )

    print("Total risk calls:", len(risk_calls))

    print(
        "Successfully assessed mandis:",
        result["risk_assessed_mandis_count"]
    )

    print("TEST 3 PASSED")

    # ----------------------------------
    # TEST 4: Risk agent exception
    # ----------------------------------

    print("\nTEST 4: Risk agent failure")
    print("--------------------------")

    def failing_risk_fetcher(crop, mandi_name):

        raise RuntimeError(
            "Simulated risk agent failure"
        )

    failure_result = attach_risk_assessments(
        crop="Tomato",
        recommendation=recommendation,
        risk_fetcher=failing_risk_fetcher
    )

    assert failure_result["status"] == "SUCCESS"

    assert (
        failure_result["best_selling_option"]
        ["risk_assessment"]["overall_risk"]
        == "UNKNOWN"
    )

    assert (
        failure_result["risk_unavailable_mandis_count"]
        == 2
    )

    assert (
        failure_result["best_lower_risk_option"]
        is None
    )

    print(
        "Recommendation status:",
        failure_result["status"]
    )

    print(
        "Risk status:",
        failure_result["best_selling_option"]
        ["risk_assessment"]["overall_risk"]
    )

    print("TEST 4 PASSED")

    # ----------------------------------
    # TEST 5: Risk unavailable
    # ----------------------------------

    print("\nTEST 5: Risk unavailable")
    print("-------------------------")

    def unavailable_risk_fetcher(crop, mandi_name):

        return {
            "status": "RISK_UNAVAILABLE",
            "warning_flags": [
                "Insufficient historical data."
            ]
        }

    unavailable_result = attach_risk_assessments(
        crop="Tomato",
        recommendation=recommendation,
        risk_fetcher=unavailable_risk_fetcher
    )

    assert (
        unavailable_result["risk_assessed_mandis_count"]
        == 0
    )

    assert (
        unavailable_result["risk_unavailable_mandis_count"]
        == 2
    )

    assert (
        unavailable_result["best_selling_option"]
        ["risk_assessment"]["overall_risk"]
        == "UNKNOWN"
    )

    assert (
        unavailable_result["best_lower_risk_option"]
        is None
    )

    print("TEST 5 PASSED")

    # ----------------------------------
    # TEST 6: Empty recommendations
    # ----------------------------------

    print("\nTEST 6: No eligible options")
    print("----------------------------")

    empty_recommendation = generate_recommendation(
        mandis=[],
        forecasts_by_mandi={},
        **COMMON_PARAMETERS
    )

    def unexpected_risk_fetcher(crop, mandi_name):

        raise AssertionError(
            "Risk should not be fetched."
        )

    empty_result = attach_risk_assessments(
        crop="Tomato",
        recommendation=empty_recommendation,
        risk_fetcher=unexpected_risk_fetcher
    )

    assert (
        empty_result["status"]
        == "NO_ELIGIBLE_SELLING_OPTIONS"
    )

    assert empty_result["best_selling_option"] is None
    assert empty_result["best_lower_risk_option"] is None

    assert empty_result["risk_assessed_mandis_count"] == 0
    assert empty_result["risk_unavailable_mandis_count"] == 0

    print("TEST 6 PASSED")

    # ----------------------------------
    # TEST 7: Preserve original data
    # ----------------------------------

    print("\nTEST 7: Preserve original recommendation")
    print("----------------------------------------")

    assert recommendation == original_recommendation

    original_profits = [
        option["net_profit"]
        for option in recommendation[
            "ranked_selling_options"
        ]
    ]

    enriched_profits = [
        option["net_profit"]
        for option in result[
            "ranked_selling_options"
        ]
    ]

    assert original_profits == enriched_profits

    print("Original recommendation unchanged.")
    print("Original profit ranking preserved.")

    print("TEST 7 PASSED")

    print("\n====================================")
    print("ALL 7 RISK INTEGRATION TESTS PASSED")
    print("====================================")


if __name__ == "__main__":
    main()
