
# distance.py

# Default maximum travel distance for farmers
DEFAULT_MAX_DISTANCE_KM = 50


# Check whether a mandi is within the allowed distance

def is_mandi_eligible(distance_km, max_distance_km=DEFAULT_MAX_DISTANCE_KM):

    if not isinstance(distance_km, (int, float)) or isinstance(distance_km, bool):
        raise ValueError("Distance must be a number.")

    if not isinstance(max_distance_km, (int, float)) or isinstance(max_distance_km, bool):
        raise ValueError("Maximum distance must be a number.")

    if distance_km < 0 or max_distance_km < 0:
        raise ValueError("Distance cannot be negative.")

    return distance_km <= max_distance_km


# Filter the mandis based on the farmer's travel limit

def filter_nearby_mandis(mandis, max_distance_km=DEFAULT_MAX_DISTANCE_KM):

    eligible_mandis = []

    for mandi in mandis:

        distance = mandi.get("road_distance_km")

        # Skip mandis without a known road distance
        if distance is None:
            continue

        if is_mandi_eligible(distance, max_distance_km):
            eligible_mandis.append(mandi)

    return eligible_mandis


# Test the distance filter

if __name__ == "__main__":

    # Sample mandi information
    mandis = [
        {
            "mandi_name": "Mandi A",
            "road_distance_km": 12
        },
        {
            "mandi_name": "Mandi B",
            "road_distance_km": 45
        },
        {
            "mandi_name": "Mandi C",
            "road_distance_km": 65
        },
        {
            "mandi_name": "Mandi D",
            "road_distance_km": None
        }
    ]

    nearby_mandis = filter_nearby_mandis(mandis)

    print("MANDIS WITHIN TRAVEL LIMIT")
    print("--------------------------")

    for mandi in nearby_mandis:
        print(
            mandi["mandi_name"],
            "-",
            mandi["road_distance_km"],
            "km"
        )
