
from geopy.geocoders import Nominatim, Photon
from geopy.exc import GeocoderTimedOut, GeocoderUnavailable


def find_mandi_coordinates(mandi_name, district):

    search_queries = [
        f"{mandi_name}, {district}, Karnataka, India",
        f"{mandi_name.replace('APMC', '').strip()} market, Karnataka, India",
        f"{mandi_name.replace('APMC', '').strip()}, Karnataka, India"
    ]

    providers = [
        ("Photon", Photon(user_agent="MandiMind_Project")),
        ("Nominatim", Nominatim(
            user_agent="MandiMind_Project",
            timeout=15
        ))
    ]

    for provider_name, geolocator in providers:

        for query in search_queries:

            try:
                print(f"Trying {provider_name}: {query}")

                if provider_name == "Photon":
                    location = geolocator.geocode(
                    query,
                    exactly_one=True
                )
                else:
                    location = geolocator.geocode(
                    query,
                    exactly_one=True,
                    addressdetails=True
                )

                if location:
                    return {
                        "status": "AUTO_FOUND",
                        "latitude": location.latitude,
                        "longitude": location.longitude,
                        "display_name": location.address,
                        "provider": provider_name
                    }

            except (GeocoderTimedOut, GeocoderUnavailable) as error:
                print(f"{provider_name} error: {error}")

    return {
        "status": "NOT_FOUND",
        "latitude": None,
        "longitude": None,
        "display_name": None,
        "provider": None
    }


if __name__ == "__main__":

    mandi = input("Enter mandi name: ")
    district = input("Enter district: ")

    result = find_mandi_coordinates(mandi, district)

    print("\nMANDI LOCATION RESULT")
    print("---------------------")

    for key, value in result.items():
        print(f"{key}: {value}")
