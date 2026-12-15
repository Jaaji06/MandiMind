
# mandi_search.py
from .road_distance import get_verified_mandi_coordinates
from math import (
    radians,
    sin,
    cos,
    sqrt,
    asin,
    isfinite
)

from market_intelligence.src.agent import (
    SURROUNDING_DISTRICTS
)


def normalise_name(value):
    """
    Normalise names for consistent comparisons.
    """

    return str(value).strip().casefold()


def get_search_districts(
    farmer_district,
    available_districts
):
    """
    Divide available districts into:
    1. Surrounding districts
    2. Remaining districts for expanded search
    """

    farmer_key = normalise_name(farmer_district)

    district_lookup = {
        normalise_name(district): district
        for district in available_districts
    }

    surrounding_lookup = {
        normalise_name(district): neighbours
        for district, neighbours
        in SURROUNDING_DISTRICTS.items()
    }

    surrounding = surrounding_lookup.get(
        farmer_key,
        [farmer_district]
    )

    nearby_keys = {
        normalise_name(district)
        for district in surrounding
    }

    nearby_keys.add(farmer_key)

    primary_districts = [
        district
        for key, district in district_lookup.items()
        if key in nearby_keys
    ]

    expansion_districts = [
        district
        for key, district in district_lookup.items()
        if key not in nearby_keys
    ]

    return {
        "primary_districts": sorted(primary_districts),
        "expansion_districts": sorted(expansion_districts)
    }


def validate_coordinates(coordinates):

    latitude, longitude = map(float, coordinates)

    if not (
        isfinite(latitude)
        and isfinite(longitude)
    ):
        raise ValueError("Coordinates must be finite.")

    if not -90 <= latitude <= 90:
        raise ValueError("Invalid latitude.")

    if not -180 <= longitude <= 180:
        raise ValueError("Invalid longitude.")

    return latitude, longitude


def calculate_straight_line_distance(
    farmer_coordinates,
    mandi_coordinates
):
    """
    Calculate great-circle distance using
    the Haversine formula.

    Returns distance in kilometres.
    """

    farmer_lat, farmer_lon = validate_coordinates(
        farmer_coordinates
    )

    mandi_lat, mandi_lon = validate_coordinates(
        mandi_coordinates
    )

    lat1 = radians(farmer_lat)
    lon1 = radians(farmer_lon)

    lat2 = radians(mandi_lat)
    lon2 = radians(mandi_lon)

    delta_lat = lat2 - lat1
    delta_lon = lon2 - lon1

    a = (
        sin(delta_lat / 2) ** 2
        + cos(lat1)
        * cos(lat2)
        * sin(delta_lon / 2) ** 2
    )

    a = max(0.0, min(1.0, a))

    earth_radius_km = 6371.0

    distance = (
        2
        * earth_radius_km
        * asin(sqrt(a))
    )

    return distance


def split_mandi_candidates(
    mandis,
    farmer_district
):
    """
    Divide crop-specific mandi candidates
    into primary and expansion groups.
    """

    available_districts = sorted({
        mandi["district"]
        for mandi in mandis
    })

    districts = get_search_districts(
        farmer_district,
        available_districts
    )

    primary_keys = {
        normalise_name(district)
        for district in districts["primary_districts"]
    }

    primary_mandis = []
    expansion_mandis = []

    for mandi in mandis:

        district_key = normalise_name(
            mandi["district"]
        )

        if district_key in primary_keys:

            primary_mandis.append(mandi)

        else:

            expansion_mandis.append(mandi)

    return {
        "primary_districts": districts[
            "primary_districts"
        ],
        "expansion_districts": districts[
            "expansion_districts"
        ],
        "primary_mandis": primary_mandis,
        "expansion_mandis": expansion_mandis
    }


def prefilter_mandi_candidates(
    mandis,
    farmer_coordinates,
    max_distance_km=50,
    distance_tolerance_km=1.0,
    coordinate_fetcher=None
):
    """
    Filter candidates before requesting
    actual road distances.

    Exclude:
    1. Unverified mandi coordinates
    2. Invalid coordinates
    3. Mandis clearly beyond the travel limit
    """

    if coordinate_fetcher is None:
        coordinate_fetcher = (
            get_verified_mandi_coordinates
        )

    farmer_coordinates = validate_coordinates(
        farmer_coordinates
    )

    if (
        not isfinite(max_distance_km)
        or max_distance_km < 0
    ):
        raise ValueError(
            "Maximum distance must be finite "
            "and non-negative."
        )

    if (
        not isfinite(distance_tolerance_km)
        or distance_tolerance_km < 0
    ):
        raise ValueError(
            "Distance tolerance must be finite "
            "and non-negative."
        )

    eligible_mandis = []
    excluded_mandis = []

    for mandi in mandis:

        mandi_name = mandi["mandi_name"]
        district = mandi["district"]

        try:

            coordinates = coordinate_fetcher(
                mandi_name,
                district
            )

            if coordinates is None:

                excluded_mandis.append({
                    "mandi_name": mandi_name,
                    "district": district,
                    "reason": (
                        "Verified mandi coordinates "
                        "unavailable"
                    )
                })

                continue

            coordinates = validate_coordinates(
                coordinates
            )

            straight_line_distance = (
                calculate_straight_line_distance(
                    farmer_coordinates,
                    coordinates
                )
            )

        except Exception as error:

            excluded_mandis.append({
                "mandi_name": mandi_name,
                "district": district,
                "reason": "Coordinate lookup failed",
                "error": str(error)
            })

            continue

        # Preliminary geographical filtering
        if straight_line_distance > (
            max_distance_km + distance_tolerance_km
        ):

            excluded_mandis.append({
                "mandi_name": mandi_name,
                "district": district,

                "straight_line_distance_km": round(
                    straight_line_distance,
                    2
                ),

                "reason": (
                    "Straight-line distance exceeds "
                    "preliminary travel limit"
                )
            })

            continue

        candidate = mandi.copy()

        candidate["mandi_coordinates"] = coordinates

        candidate["straight_line_distance_km"] = round(
            straight_line_distance,
            3
        )

        candidate["coordinate_verification_status"] = (
            "VERIFIED"
        )

        eligible_mandis.append(candidate)

    eligible_mandis.sort(
        key=lambda mandi: mandi[
            "straight_line_distance_km"
        ]
    )

    return {
        "eligible_mandis": eligible_mandis,
        "excluded_mandis": excluded_mandis,
        "total_candidates": len(mandis),
        "eligible_count": len(eligible_mandis),
        "excluded_count": len(excluded_mandis)
    }
