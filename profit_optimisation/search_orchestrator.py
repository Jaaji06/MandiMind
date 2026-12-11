
# search_orchestrator.py

from datetime import date
from math import isfinite

from .market_data_adapter import get_all_crop_mandis

from .mandi_search import (
    split_mandi_candidates,
    prefilter_mandi_candidates,
    normalise_name
)

from .road_distance import (
    calculate_distances_for_mandis
)

from .forecast_integration import (
    fetch_mandi_forecast
)

from .recommendation_engine import (
    generate_recommendation
)

from .risk_integration import (
    attach_risk_assessments
)


def get_mandi_key(mandi):

    return (
        normalise_name(mandi["district"]),
        normalise_name(mandi["mandi_name"])
    )


def evaluate_search_group(
    crop,
    mandis,
    farmer_location,
    farmer_coordinates,
    recommendation_parameters,
    forecast_steps=7
):
    """
    Evaluate one group of mandi candidates.
    """

    max_distance_km = recommendation_parameters.get(
        "max_distance_km", 50
    )

    max_storage_days = recommendation_parameters[
        "max_storage_days"
    ]

    # 1. Preliminary coordinate and distance filtering
    prefilter_result = prefilter_mandi_candidates(
        mandis=mandis,
        farmer_coordinates=farmer_coordinates,
        max_distance_km=max_distance_km
    )

    candidates = prefilter_result["eligible_mandis"]

    excluded_mandis = list(
        prefilter_result["excluded_mandis"]
    )

    routed_mandis = []
    forecasts_by_mandi = {}

    # 2. Request road distances only for eligible candidates
    if candidates:

        distance_results = calculate_distances_for_mandis(
            mandis=candidates,
            farmer_location=farmer_location,
            farmer_coordinates=farmer_coordinates
        )

        distance_lookup = {
            get_mandi_key(row): row
            for row in distance_results.to_dict(
                orient="records"
            )
        }

        for mandi in candidates:

            key = get_mandi_key(mandi)

            distance_result = distance_lookup.get(key)

            if (
                distance_result is None
                or distance_result.get("status") != "SUCCESS"
            ):

                excluded_mandis.append({
                    "mandi_name": mandi["mandi_name"],
                    "district": mandi["district"],
                    "reason": "Road distance unavailable",
                    "error": (
                        distance_result.get("error")
                        if distance_result else None
                    )
                })

                continue

            try:

                distance = float(
                    distance_result["road_distance_km"]
                )

                if not isfinite(distance) or distance < 0:
                    raise ValueError("Invalid road distance")

            except (ValueError, TypeError, KeyError):

                excluded_mandis.append({
                    "mandi_name": mandi["mandi_name"],
                    "district": mandi["district"],
                    "reason": "Invalid road distance"
                })

                continue

            # Strict road-distance limit
            if distance > max_distance_km:

                excluded_mandis.append({
                    "mandi_name": mandi["mandi_name"],
                    "district": mandi["district"],
                    "road_distance_km": distance,
                    "reason": (
                        "Road distance exceeds "
                        "maximum travel distance"
                    )
                })

                continue

            candidate = mandi.copy()

            candidate["road_distance_km"] = distance

            routed_mandis.append(candidate)

    # 3. Fetch forecasts only for road-eligible mandis
    if max_storage_days > 0:

        for mandi in routed_mandis:

            key = get_mandi_key(mandi)

            forecasts_by_mandi[key] = fetch_mandi_forecast(
                crop=crop,
                mandi_name=mandi["mandi_name"],
                steps=forecast_steps
            )

    # 4. Generate selling recommendation
    recommendation = generate_recommendation(
        mandis=routed_mandis,
        forecasts_by_mandi=forecasts_by_mandi,
        **recommendation_parameters
    )

    recommendation["excluded_options"].extend(
        excluded_mandis
    )

    # 5. Return results and search statistics
    return {
        "recommendation": recommendation,

        "routed_mandis": routed_mandis,

        "forecasts_by_mandi": forecasts_by_mandi,

        "prefilter_exclusions": excluded_mandis,

        "statistics": {
            "original_candidates": len(mandis),

            "prefilter_eligible": len(candidates),

            "prefilter_excluded": (
                prefilter_result["excluded_count"]
            ),

            "routing_requests": len(candidates),

            "road_eligible": len(routed_mandis),

            "forecast_requests": len(
                forecasts_by_mandi
            ),

            "evaluated_selling_options": (
                recommendation[
                    "total_evaluated_options"
                ]
            )
        }
    }


def run_intelligent_mandi_search(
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
    Perform a two-phase mandi search.

    Phase 1: Surrounding districts.
    Phase 2: Remaining districts, only when needed.
    """

    recommendation_parameters = {
        "quantity_quintals": quantity_quintals,

        "existing_spoilage_rate": (
            existing_spoilage_rate
        ),

        "daily_spoilage_rate": daily_spoilage_rate,

        "max_storage_days": max_storage_days,

        "fixed_transport_charge": (
            fixed_transport_charge
        ),

        "transport_cost_per_km": (
            transport_cost_per_km
        ),

        "storage_cost_per_quintal_per_day": (
            storage_cost_per_quintal_per_day
        ),

        "handling_cost_per_quintal": (
            handling_cost_per_quintal
        ),

        "other_costs": other_costs,

        "max_distance_km": max_distance_km,

        "as_of_date": date.today()
    }

    # 1. Load all crop-specific mandis
    all_mandis = get_all_crop_mandis(crop)

    # 2. Divide candidates into search groups
    groups = split_mandi_candidates(
        mandis=all_mandis,
        farmer_district=farmer_district
    )

    # 3. Evaluate surrounding districts
    primary_result = evaluate_search_group(
        crop=crop,
        mandis=groups["primary_mandis"],
        farmer_location=farmer_location,
        farmer_coordinates=farmer_coordinates,
        recommendation_parameters=(
            recommendation_parameters
        ),
        forecast_steps=forecast_steps
    )

    final_recommendation = primary_result[
        "recommendation"
    ]

    expansion_result = None

    search_expanded = False

    search_phase = "PRIMARY"

    # 4. Expand only if no profitable option exists
    if (
        final_recommendation["status"] != "SUCCESS"
        and groups["expansion_mandis"]
    ):

        search_expanded = True

        search_phase = "EXPANDED"

        expansion_result = evaluate_search_group(
            crop=crop,
            mandis=groups["expansion_mandis"],
            farmer_location=farmer_location,
            farmer_coordinates=farmer_coordinates,
            recommendation_parameters=(
                recommendation_parameters
            ),
            forecast_steps=forecast_steps
        )

        # Combine both search groups
        combined_mandis = (
            primary_result["routed_mandis"]
            + expansion_result["routed_mandis"]
        )

        combined_forecasts = {
            **primary_result["forecasts_by_mandi"],
            **expansion_result["forecasts_by_mandi"]
        }

        # Compare all evaluated mandis together
        final_recommendation = generate_recommendation(
            mandis=combined_mandis,
            forecasts_by_mandi=combined_forecasts,
            **recommendation_parameters
        )

        final_recommendation[
            "excluded_options"
        ].extend(
            primary_result["prefilter_exclusions"]
            + expansion_result["prefilter_exclusions"]
        )

    # 5. Attach risk information
    final_recommendation = attach_risk_assessments(
        crop=crop,
        recommendation=final_recommendation
    )

    # 6. Attach search metadata
    final_recommendation.update({

        "crop": crop,

        "farmer_district": farmer_district,

        "farmer_location": farmer_location,

        "max_distance_km": max_distance_km,

        "max_storage_days": max_storage_days,

        "search_phase": search_phase,

        "search_expanded": search_expanded,

        "total_crop_candidates": len(all_mandis),

        "primary_districts": groups[
            "primary_districts"
        ],

        "expansion_districts": groups[
            "expansion_districts"
        ],

        "primary_search_statistics": (
            primary_result["statistics"]
        ),

        "expansion_search_statistics": (
            expansion_result["statistics"]
            if expansion_result else None
        )
    })

    return final_recommendation
