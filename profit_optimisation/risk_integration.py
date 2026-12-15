
# risk_integration.py

from copy import deepcopy

from .forecast_integration import fetch_mandi_risk


def get_mandi_key(option):
    """
    Generate a consistent identifier for each mandi.
    """

    return (
        option["district"].strip().lower(),
        option["mandi_name"].strip().lower()
    )


def attach_risk_assessments(
    crop,
    recommendation,
    risk_fetcher=None
):
    """
    Attach Member 2's risk assessments to the
    ranked selling options.

    Risk is fetched only once per unique mandi.
    Original profit rankings are preserved.
    """

    if risk_fetcher is None:
        risk_fetcher = fetch_mandi_risk

    # Preserve the original recommendation
    result = deepcopy(recommendation)

    ranked_options = result.get(
        "ranked_selling_options", []
    )

    risk_cache = {}

    # 1. Fetch risk once for each unique mandi
    for option in ranked_options:

        key = get_mandi_key(option)

        if key in risk_cache:
            continue

        try:

            risk = risk_fetcher(
                crop,
                option["mandi_name"]
            )

            if risk.get("status") != "SUCCESS":

                risk_cache[key] = {
                    "status": "RISK_UNAVAILABLE",
                    "price_risk": "UNKNOWN",
                    "data_risk": "UNKNOWN",
                    "forecast_risk": "UNKNOWN",
                    "overall_risk": "UNKNOWN",
                    "trend": "UNKNOWN",
                    "warning_flags": risk.get(
                        "warning_flags", []
                    )
                }

            else:

                risk_cache[key] = {
                    "status": "SUCCESS",
                    "evaluated_model": risk.get("evaluated_model"),
                    "last_observation": risk.get("last_observation"),
                    "price_risk": risk.get(
                        "price_risk", "UNKNOWN"
                    ),
                    "data_risk": risk.get(
                        "data_risk", "UNKNOWN"
                    ),
                    "forecast_risk": risk.get(
                        "forecast_risk", "UNKNOWN"
                    ),
                    "overall_risk": risk.get(
                        "overall_risk", "UNKNOWN"
                    ),
                    "trend": risk.get(
                        "trend", "UNKNOWN"
                    ),
                    "warning_flags": risk.get(
                        "warning_flags", []
                    )
                }

        except Exception as error:

            risk_cache[key] = {
                "status": "RISK_UNAVAILABLE",
                "price_risk": "UNKNOWN",
                "data_risk": "UNKNOWN",
                "forecast_risk": "UNKNOWN",
                "overall_risk": "UNKNOWN",
                "trend": "UNKNOWN",
                "warning_flags": [str(error)]
            }

    # 2. Helper to attach risk information
    def enrich_option(option):

        if option is None:
            return None

        key = get_mandi_key(option)

        risk = risk_cache.get(key, {
            "status": "RISK_UNAVAILABLE",
            "overall_risk": "UNKNOWN",
            "warning_flags": []
        })

        option["risk_assessment"] = deepcopy(risk)

        return option

    # 3. Attach risk to every ranked option
    result["ranked_selling_options"] = [
        enrich_option(option)
        for option in ranked_options
    ]

    # 4. Attach risk to the main recommendations
    for field in [
        "best_selling_option",
        "best_immediate_option",
        "best_future_option"
    ]:

        result[field] = enrich_option(
            result.get(field)
        )

    # 5. Generate warnings for the best option
    warnings = list(result.get("warnings", []))

    best = result.get("best_selling_option")

    if best:

        risk = best["risk_assessment"]

        overall_risk = str(
            risk.get("overall_risk", "UNKNOWN")
        ).upper()

        if overall_risk in ("HIGH", "VERY HIGH", "VERY_HIGH"):

            warnings.append(
                "The highest-profit selling option "
                "has high overall market risk. "
                "Review the risk information before "
                "making a selling decision."
            )

        elif overall_risk == "MEDIUM":

            warnings.append(
                "The recommended mandi has medium "
                "overall market risk."
            )

        elif overall_risk == "UNKNOWN":

            warnings.append(
                "Risk assessment is unavailable or "
                "inconclusive for the recommended mandi."
            )

        for warning in risk.get("warning_flags", []):

            if warning not in warnings:
                warnings.append(warning)

    # 6. Identify lower-risk profitable alternatives
    lower_risk_options = []

    risk_levels = {
        "LOW": 1,
        "MEDIUM": 2,
        "HIGH": 3,
        "VERY HIGH": 4,
        "VERY_HIGH": 4
    }

    if best:

        best_risk = str(
            best["risk_assessment"].get(
                "overall_risk", "UNKNOWN"
            )
        ).upper()

        best_risk_level = risk_levels.get(best_risk)

        if best_risk_level is not None:

            for option in result["ranked_selling_options"]:

                if option["net_profit"] <= 0:
                    continue

                option_risk = str(
                    option["risk_assessment"].get(
                        "overall_risk", "UNKNOWN"
                    )
                ).upper()

                option_level = risk_levels.get(
                    option_risk
                )

                if (
                    option_level is not None
                    and option_level < best_risk_level
                ):

                    lower_risk_options.append(option)

    best_lower_risk_option = (
        lower_risk_options[0]
        if lower_risk_options else None
    )

    # 7. Calculate the profit-risk trade-off
    profit_tradeoff = None

    if best and best_lower_risk_option:

        profit_tradeoff = round(
            best["net_profit"]
            - best_lower_risk_option["net_profit"],
            2
        )

    # 8. Return enriched recommendation
    result["warnings"] = warnings

    result["best_lower_risk_option"] = (
        best_lower_risk_option
    )

    result["profit_tradeoff_for_lower_risk"] = (
        profit_tradeoff
    )

    result["risk_assessed_mandis_count"] = sum(
        risk["status"] == "SUCCESS"
        for risk in risk_cache.values()
    )

    result["risk_unavailable_mandis_count"] = sum(
        risk["status"] != "SUCCESS"
        for risk in risk_cache.values()
    )

    result["risk_ranking_policy"] = (
        "Expected net profit ranking preserved. "
        "Risk information and lower-risk alternatives "
        "are provided separately."
    )

    return result
