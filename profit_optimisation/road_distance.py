
import time
from pathlib import Path

import pandas as pd
import requests


# --------------------------------------------------
# 1. PROJECT PATHS AND CONFIGURATION
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent

MANDI_CSV = (
    BASE_DIR
    / "market_intelligence"
    / "data"
    / "mandi_operating_days.csv"
)

# Only coordinates explicitly marked VERIFIED in this file
# are used by the automated profit-optimisation pipeline.
MANDI_COORDINATES_FILE = (
    BASE_DIR
    / "market_intelligence"
    / "data"
    / "mandi_coordinates.csv"
)

CACHE_DIR = Path(__file__).resolve().parent / "cache"
CACHE_FILE = CACHE_DIR / "geocode_cache.csv"

OUTPUT_FILE = (
    Path(__file__).resolve().parent
    / "road_distance_results.csv"
)

GEOCODING_URL = "https://nominatim.openstreetmap.org/search"
ROUTING_URL = "https://router.project-osrm.org/route/v1/driving"

session = requests.Session()

session.headers.update({
    "User-Agent": "MandiMind/1.0 (student project)"
})


# Coordinates currently registered for testing.
# Verify each coordinate against the actual mandi
# before using it for farmer recommendations.

KNOWN_MANDI_COORDINATES = {
    ("ramanagara apmc", "bengaluru"): (12.716752425381864, 77.27446154699552)

    }


# --------------------------------------------------
# 2. LOAD COORDINATE CACHE
# --------------------------------------------------

def load_cache():
    """Load previously saved location coordinates."""

    CACHE_DIR.mkdir(parents=True, exist_ok=True)

    if CACHE_FILE.exists():
        return pd.read_csv(CACHE_FILE)

    return pd.DataFrame(
        columns=[
            "query",
            "latitude",
            "longitude",
            "postcode",
            "display_name"
        ]
    )


# --------------------------------------------------
# 3. GEOCODING
# --------------------------------------------------

def geocode_location(location_query, return_details=False):
    """
    Convert an address into coordinates.

    Optionally return the matched PIN code and address.
    """

    cache = load_cache()

    existing = cache[
        cache["query"].astype(str).str.lower()
        == location_query.lower()
    ]

    if not existing.empty:

        row = existing.iloc[0]

        if not return_details:
            return (
                float(row["latitude"]),
                float(row["longitude"])
            )

        if (
            "postcode" in cache.columns
            and pd.notna(row.get("postcode"))
        ):
            return {
                "latitude": float(row["latitude"]),
                "longitude": float(row["longitude"]),
                "postcode": str(row["postcode"]),
                "display_name": str(
                    row.get("display_name", "")
                )
            }

    print("Finding coordinates for:", location_query)

    # Respect the public geocoding service's usage policy.
    time.sleep(1.1)

    response = session.get(
        GEOCODING_URL,
        params={
            "q": location_query,
            "format": "jsonv2",
            "addressdetails": 1,
            "limit": 1
        },
        timeout=30
    )

    response.raise_for_status()

    results = response.json()

    if not results:
        raise ValueError(
            f"Could not find location: {location_query}"
        )

    result = results[0]

    latitude = float(result["lat"])
    longitude = float(result["lon"])

    address_details = result.get("address", {})

    postcode = address_details.get("postcode")

    display_name = result.get("display_name", "")

    print("Matched location:", display_name)
    print("Matched PIN code:", postcode)

    # Save coordinates and address details.
    new_row = pd.DataFrame([{
        "query": location_query,
        "latitude": latitude,
        "longitude": longitude,
        "postcode": postcode,
        "display_name": display_name
    }])

    updated_cache = pd.concat(
        [cache, new_row],
        ignore_index=True
    )

    updated_cache.to_csv(CACHE_FILE, index=False)

    if return_details:
        return {
            "latitude": latitude,
            "longitude": longitude,
            "postcode": postcode,
            "display_name": display_name
        }

    return latitude, longitude


# --------------------------------------------------
# 4. GET MANDI ADDRESS
# --------------------------------------------------

def get_mandi_address(mandi_name, district):
    """Find the mandi address in the existing CSV."""

    df = pd.read_csv(MANDI_CSV)

    match = df[
        (
            df["mandi_name"].str.strip().str.lower()
            == mandi_name.strip().lower()
        )
        &
        (
            df["district"].str.strip().str.lower()
            == district.strip().lower()
        )
    ]

    if match.empty:
        raise ValueError(
            f"Mandi not found: {mandi_name}, {district}"
        )

    address = match.iloc[0]["address"]

    if pd.isna(address) or not str(address).strip():
        raise ValueError("Mandi address is missing.")

    return str(address)


def get_verified_mandi_coordinates(mandi_name, district):
    """
    Read manually checked mandi coordinates.

    Required CSV columns:
    district, mandi_name, latitude, longitude, verification_status

    Only rows marked VERIFIED are accepted.
    """
    if not MANDI_COORDINATES_FILE.exists():
        return None

    df = pd.read_csv(MANDI_COORDINATES_FILE)

    required = {
        "district",
        "mandi_name",
        "latitude",
        "longitude",
        "verification_status"
    }

    missing = required.difference(df.columns)
    if missing:
        raise ValueError(
            "mandi_coordinates.csv is missing columns: "
            + ", ".join(sorted(missing))
        )

    match = df[
        df["mandi_name"].astype(str).str.strip().str.lower().eq(
            mandi_name.strip().lower()
        )
        & df["district"].astype(str).str.strip().str.lower().eq(
            district.strip().lower()
        )
        & df["verification_status"].astype(str).str.strip().str.upper().eq(
            "VERIFIED"
        )
    ]

    if match.empty:
        return None

    row = match.iloc[0]
    latitude = float(row["latitude"])
    longitude = float(row["longitude"])

    if not (-90 <= latitude <= 90 and -180 <= longitude <= 180):
        raise ValueError(
            f"Invalid registered coordinates for {mandi_name}."
        )

    return latitude, longitude


# --------------------------------------------------
# 5. CALCULATE ROAD DISTANCE
# --------------------------------------------------

def calculate_road_distance(
    farmer_location,
    mandi_name,
    mandi_district,
    farmer_coordinates=None,
    require_verified_mandi_coordinates=False
):
    """
    Calculate road distance between farmer and mandi.

    Automated recommendations can require manually verified
    mandi coordinates. The standalone test can still use the
    older geocoding fallback for exploration.
    """

    # Get the mandi address from the existing CSV.
   
    farmer_query = (
        f"{farmer_location}, Karnataka, India"
    )

    # ----------------------------------------------
    # A. FIND FARMER COORDINATES
    # ----------------------------------------------

    if farmer_coordinates is not None:

        # Use coordinates selected by the farmer on a map.
        farmer_lat, farmer_lon = farmer_coordinates

        if not (-90 <= farmer_lat <= 90):
            raise ValueError("Invalid farmer latitude.")

        if not (-180 <= farmer_lon <= 180):
            raise ValueError("Invalid farmer longitude.")

        print("Using map-selected farmer coordinates.")

    else:

        # Find farmer coordinates using the address.
        
        farmer_result = geocode_location(
            farmer_query,
            return_details=True
        )

        farmer_lat = farmer_result["latitude"]
        farmer_lon = farmer_result["longitude"]

        returned_pin = farmer_result["postcode"]

        # Extract entered PIN code if provided.
        entered_pin = farmer_location.split(",")[-1].strip()

        if entered_pin.isdigit():

            if not returned_pin:
                raise ValueError(
                    "Could not verify your PIN code. "
                    "Please provide a more detailed address "
                    "or select your location on the map."
                )

            if entered_pin != returned_pin:
                raise ValueError(
                    f"PIN code mismatch! You entered "
                    f"{entered_pin}, but the matched location "
                    f"has PIN code {returned_pin}. "
                    "Please verify your location or select it on the map."
                )

    print(
        "Farmer coordinates:",
        farmer_lat,
        farmer_lon
    )

    # ----------------------------------------------
    # B. FIND MANDI COORDINATES
    # ----------------------------------------------

    mandi_key = (
        mandi_name.strip().lower(),
        mandi_district.strip().lower()
    )

    # First choice: coordinates manually checked and marked VERIFIED.
    mandi_coordinates = get_verified_mandi_coordinates(
        mandi_name,
        mandi_district
    )

    if mandi_coordinates is not None:
        print("Using manually verified mandi coordinates.")

    # Automated recommendations must not silently use a guessed
    # geocoding result or an old test coordinate.
    elif require_verified_mandi_coordinates:
        raise ValueError(
            f"Verified coordinates are not registered for "
            f"{mandi_name}, {mandi_district}. Add and verify this "
            f"mandi in market_intelligence/data/mandi_coordinates.csv."
        )

    else:
        # Standalone/manual testing fallback only.
        mandi_coordinates = KNOWN_MANDI_COORDINATES.get(mandi_key)

        if mandi_coordinates is not None:
            print(
                "WARNING: Using a test coordinate. "
                "Verify the actual mandi entrance before recommendations."
            )

        else:
            # Include the district in the simpler search query.
            mandi_address = get_mandi_address(
            mandi_name,
            mandi_district
            )

            mandi_queries = [
                f"{mandi_address}, India",
                f"{mandi_name}, {mandi_district}, Karnataka, India"
            ]

            for query in mandi_queries:
                try:
                    mandi_coordinates = geocode_location(query)
                    break
                except ValueError:
                    print(
                        "Address not found. "
                        "Trying the next search query..."
                    )

    if mandi_coordinates is None:
        raise ValueError(
            f"Could not locate {mandi_name}. "
            "Please verify its address."
        )

    mandi_lat, mandi_lon = mandi_coordinates

    print(
        "Mandi coordinates:",
        mandi_lat,
        mandi_lon
    )

    # ----------------------------------------------
    # C. CALCULATE ROAD DISTANCE USING OSRM
    # ----------------------------------------------

    # OSRM requires longitude first, latitude second.
    coordinates = (
        f"{farmer_lon},{farmer_lat};"
        f"{mandi_lon},{mandi_lat}"
    )

    response = session.get(
        f"{ROUTING_URL}/{coordinates}",
        params={
            "overview": "false"
        },
        timeout=30
    )

    response.raise_for_status()

    route_data = response.json()

    if route_data.get("code") != "Ok":
        raise ValueError(
            "Could not calculate a road route."
        )

    routes = route_data.get("routes", [])

    if not routes:
        raise ValueError(
            "No road route was returned."
        )

    distance_meters = routes[0]["distance"]

    distance_km = distance_meters / 1000

    return round(distance_km, 2)


# --------------------------------------------------
# 6. CALCULATE DISTANCES FOR ALL MANDIS
# --------------------------------------------------

def calculate_distances_for_all_mandis(
    farmer_location,
    farmer_coordinates
):
    """
    Calculate road distances from one farmer location
    to every unique mandi in the dataset.

    Save successful and failed results in a CSV file.
    """

    if farmer_coordinates is None:
        raise ValueError(
            "Farmer map coordinates are required."
        )

    # Read the existing mandi dataset.
    df = pd.read_csv(MANDI_CSV)

    # Check required columns.
    required_columns = ["district", "mandi_name"]

    for column in required_columns:
        if column not in df.columns:
            raise ValueError(
                f"Missing column in mandi CSV: {column}"
            )

    # Remove rows without mandi names or districts.
    df = df.dropna(
        subset=["district", "mandi_name"]
    )

    # Avoid calculating the same mandi more than once.
    df = df.drop_duplicates(
        subset=["district", "mandi_name"]
    )

    results = []

    print("\nCALCULATING DISTANCES TO ALL MANDIS")
    print("-----------------------------------")

    total_mandis = len(df)

    for index, row in df.iterrows():

        mandi_name = str(row["mandi_name"]).strip()
        district = str(row["district"]).strip()

        print(
            f"\nProcessing {index + 1}/{total_mandis}: "
            f"{mandi_name}, {district}"
        )

        try:

            distance = calculate_road_distance(
                farmer_location=farmer_location,
                mandi_name=mandi_name,
                mandi_district=district,
                farmer_coordinates=farmer_coordinates
            )

            results.append({
                "district": district,
                "mandi_name": mandi_name,
                "road_distance_km": distance,
                "status": "SUCCESS",
                "error": None
            })

            print("Road distance:", distance, "km")

        except (
            ValueError,
            requests.RequestException
        ) as error:

            results.append({
                "district": district,
                "mandi_name": mandi_name,
                "road_distance_km": None,
                "status": "FAILED",
                "error": str(error)
            })

            print("Could not calculate:", error)

        # Avoid sending requests too quickly.
        time.sleep(0.2)

    # Convert results into a DataFrame.
    results_df = pd.DataFrame(results)

    # Save results.
    results_df.to_csv(
        OUTPUT_FILE,
        index=False
    )

    successful = (
        results_df["status"] == "SUCCESS"
    ).sum()

    failed = (
        results_df["status"] == "FAILED"
    ).sum()

    print("\nALL-MANDI DISTANCE SUMMARY")
    print("--------------------------")
    print("Total mandis:", total_mandis)
    print("Successful:", successful)
    print("Failed:", failed)
    print("Saved results to:", OUTPUT_FILE)

    return results_df


def calculate_distances_for_mandis(
    mandis,
    farmer_location,
    farmer_coordinates
):
    """
    Calculate road distances only for the
    candidate mandis received from Market Intelligence.
    """

    if farmer_coordinates is None:
        raise ValueError("Farmer map coordinates are required.")

    results = []
    processed = set()

    for mandi in mandis:

        mandi_name = mandi["mandi_name"]
        district = mandi["district"]

        # Avoid processing duplicate mandis.
        key = (mandi_name.lower(), district.lower())

        if key in processed:
            continue

        processed.add(key)

        try:
            distance = calculate_road_distance(
                farmer_location=farmer_location,
                mandi_name=mandi_name,
                mandi_district=district,
                farmer_coordinates=farmer_coordinates,
                require_verified_mandi_coordinates=True
            )

            results.append({
                "mandi_name": mandi_name,
                "district": district,
                "road_distance_km": distance,
                "status": "SUCCESS",
                "error": None
            })

        except (ValueError, requests.RequestException) as error:

            results.append({
                "mandi_name": mandi_name,
                "district": district,
                "road_distance_km": None,
                "status": "FAILED",
                "error": str(error)
            })

    return pd.DataFrame(results)


if __name__ == "__main__":

    print("\nMANDIMIND ROAD DISTANCE TEST")
    print("----------------------------")

    farmer_district = input("Farmer district: ").strip()
    farmer_city = input("Farmer city/town/village: ").strip()
    pin_code = input("PIN code (optional): ").strip()

    farmer_location = farmer_city

    if pin_code:
        farmer_location += f", {pin_code}"

    print("\nLOCATION SELECTION")
    print("1. Use address and PIN code")
    print("2. Use map-selected coordinates")

    location_choice = input("Choose option (1/2): ").strip()

    farmer_coordinates = None

    if location_choice == "2":

        try:
            farmer_lat = float(input("Enter map latitude: "))
            farmer_lon = float(input("Enter map longitude: "))

            farmer_coordinates = (farmer_lat, farmer_lon)

        except ValueError:
            print("Invalid coordinates. Please enter numbers.")
            raise SystemExit(1)

    elif location_choice != "1":

        print("Invalid choice.")
        raise SystemExit(1)

    mandi_district = input("Mandi district: ").strip()
    mandi_name = input("Mandi name: ").strip()

    try:

        distance = calculate_road_distance(
            farmer_location=farmer_location,
            mandi_name=mandi_name,
            mandi_district=mandi_district,
            farmer_coordinates=farmer_coordinates
        )

        print("\nROAD DISTANCE RESULT")
        print("--------------------")
        print("Farmer location:", farmer_location)
        print("Farmer district:", farmer_district)
        print("Destination:", mandi_name)
        print("Road distance:", distance, "km")

    except (
        ValueError,
        requests.RequestException
    ) as error:

        print("\nDistance calculation failed:", error)