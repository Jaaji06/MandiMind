
from market_intelligence.src.agent import run_market_intelligence
from .road_distance import calculate_distances_for_mandis
from .decision_engine import evaluate_mandis

def get_market_data(crop, farmer_location):
    """
    Fetch current mandi prices from Member 1's agent.
    """

    market_data = run_market_intelligence(
        crop=crop,
        farmer_location=farmer_location
    )

    if not market_data:
        raise ValueError("Market Intelligence returned no data.")

    mandis = market_data.get("mandis", [])

    if not mandis:
        raise ValueError(
            f"No mandi data found for crop: {crop}"
        )

    print("\nMARKET INTELLIGENCE DATA")
    print("-----------------------")
    print("Crop:", market_data.get("crop"))
    print("Farmer location:", market_data.get("farmer_origin"))
    print("Available mandis:", len(mandis))

    for mandi in mandis:
        print(
            mandi["mandi_name"],
            "| District:", mandi["district"],
            "| Current price:", mandi["current_modal_price"],
            "| Source:", mandi["data_source"]
        )

    return mandis


def run_profit_optimisation(
    crop,
    farmer_location,
    farmer_coordinates,
    quantity_quintals,
    storage_days,
    spoilage_rate,
    fixed_transport_charge,
    transport_cost_per_km,
    storage_cost_per_quintal_per_day,
    handling_cost_per_quintal,
    other_costs=0,
    max_distance_km=50,
    selling_date=None
):
    """
    Fetch market data, calculate road distances,
    and recommend the mandi with the highest net profit.
    """

    # Step 1: Get candidate mandis from Member 1
    mandis = get_market_data(crop, farmer_location)

    # Step 2: Calculate road distances for all candidate mandis
    distance_results = calculate_distances_for_mandis(
        mandis=mandis,
        farmer_location=farmer_location,
        farmer_coordinates=farmer_coordinates
    )

    # Step 3: Match calculated distances with mandi records
    distance_lookup = {}

    for result in distance_results.to_dict(orient="records"):
        key = (
            result["mandi_name"].strip().lower(),
            result["district"].strip().lower()
        )
        distance_lookup[key] = result

    updated_mandis = []

    for mandi in mandis:
        key = (
            mandi["mandi_name"].strip().lower(),
            mandi["district"].strip().lower()
        )

        distance_info = distance_lookup.get(key)

        if distance_info and distance_info["status"] == "SUCCESS":
            mandi["road_distance_km"] = distance_info["road_distance_km"]
        else:
            mandi["road_distance_km"] = None

        updated_mandis.append(mandi)

    # Step 4: Calculate and compare expected net profits
    recommendation = evaluate_mandis(
        mandis=updated_mandis,
        quantity_quintals=quantity_quintals,
        storage_days=storage_days,
        spoilage_rate=spoilage_rate,
        fixed_transport_charge=fixed_transport_charge,
        transport_cost_per_km=transport_cost_per_km,
        storage_cost_per_quintal_per_day=storage_cost_per_quintal_per_day,
        handling_cost_per_quintal=handling_cost_per_quintal,
        other_costs=other_costs,
        max_distance_km=max_distance_km,
        selling_date=selling_date
    )

    return recommendation




if __name__ == "__main__":

    crop = input("Enter crop name: ")
    farmer_location = input("Enter farmer location: ")

    latitude = float(input("Enter farmer map latitude: "))
    longitude = float(input("Enter farmer map longitude: "))

    quantity = float(input("Enter quantity in quintals: "))
    storage_days = int(input("Enter storage days: "))
    spoilage_rate = float(input("Enter spoilage rate (example: 0.05 for 5%): "))

    recommendation = run_profit_optimisation(
        crop=crop,
        farmer_location=farmer_location,
        farmer_coordinates=(latitude, longitude),
        quantity_quintals=quantity,
        storage_days=storage_days,
        spoilage_rate=spoilage_rate,
        fixed_transport_charge=500,
        transport_cost_per_km=15,
        storage_cost_per_quintal_per_day=3,
        handling_cost_per_quintal=5,
        other_costs=100,
        max_distance_km=50
    )

    print("\nFINAL MANDI RECOMMENDATION")
    print("--------------------------")
    print("Status:", recommendation["status"])

    if recommendation.get("best_mandi"):
        print("Best mandi:", recommendation["best_mandi"]["mandi_name"])
        print("Expected net profit: ₹", round(
            recommendation["best_mandi"]["net_profit"], 2
        ))

    print("\nRANKING:")
    for index, mandi in enumerate(recommendation["ranked_mandis"], start=1):
        print(
            index,
            mandi["mandi_name"],
            "| Distance:", mandi["road_distance_km"], "km",
            "| Net profit: ₹", round(mandi["net_profit"], 2)
        )

    print("\nEXCLUDED MANDIS:")
    for mandi in recommendation["excluded_mandis"]:
        print(mandi)
