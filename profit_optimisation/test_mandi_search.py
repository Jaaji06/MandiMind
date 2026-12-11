
from .market_data_adapter import get_all_crop_mandis

from .mandi_search import (
    split_mandi_candidates,
    prefilter_mandi_candidates
)


def main():

    print("\nMANDI CANDIDATE SEARCH TEST")
    print("============================")

    crop = "Tomato"

    farmer_district = "Ramanagara"

    farmer_coordinates = (
        12.71690691108802,
        77.27503406080739
    )

    max_distance_km = 50

    print("Crop:", crop)
    print("Farmer district:", farmer_district)
    print("Maximum travel distance:", max_distance_km)

    # 1. Collect all crop-specific markets
    mandis = get_all_crop_mandis(crop)

    print(
        "\nTotal crop-specific mandis:",
        len(mandis)
    )

    # 2. Split into search groups
    groups = split_mandi_candidates(
        mandis=mandis,
        farmer_district=farmer_district
    )

    print("\nPRIMARY SEARCH")
    print("--------------")

    print(
        "Districts:",
        groups["primary_districts"]
    )

    print(
        "Candidates:",
        len(groups["primary_mandis"])
    )

    print("\nEXPANSION SEARCH")
    print("----------------")

    print(
        "Districts:",
        groups["expansion_districts"]
    )

    print(
        "Candidates:",
        len(groups["expansion_mandis"])
    )

    # 3. Pre-filter primary candidates
    primary_result = prefilter_mandi_candidates(
        mandis=groups["primary_mandis"],
        farmer_coordinates=farmer_coordinates,
        max_distance_km=max_distance_km
    )

    # 4. Pre-filter expansion candidates
    expansion_result = prefilter_mandi_candidates(
        mandis=groups["expansion_mandis"],
        farmer_coordinates=farmer_coordinates,
        max_distance_km=max_distance_km
    )

    for label, result in [
        ("PRIMARY", primary_result),
        ("EXPANSION", expansion_result)
    ]:

        print(f"\n{label} ELIGIBLE CANDIDATES")
        print("-" * 40)

        for mandi in result["eligible_mandis"]:

            print(
                mandi["mandi_name"],
                "| District:", mandi["district"],
                "| Straight-line distance:",
                mandi["straight_line_distance_km"],
                "km"
            )

        print(f"\n{label} EXCLUDED CANDIDATES")
        print("-" * 40)

        for mandi in result["excluded_mandis"]:
            print(mandi)

    # 5. Summary
    total_eligible = (
        primary_result["eligible_count"]
        + expansion_result["eligible_count"]
    )

    total_excluded = (
        primary_result["excluded_count"]
        + expansion_result["excluded_count"]
    )

    print("\nSEARCH SUMMARY")
    print("--------------")

    print("Original candidates:", len(mandis))

    print(
        "Primary eligible:",
        primary_result["eligible_count"]
    )

    print(
        "Expansion eligible:",
        expansion_result["eligible_count"]
    )

    print("Total eligible:", total_eligible)
    print("Total excluded:", total_excluded)

    print(
        "Potential OSRM requests avoided:",
        total_excluded
    )

    assert (
        total_eligible + total_excluded
        == len(mandis)
    )

    for result in [
        primary_result,
        expansion_result
    ]:

        for mandi in result["eligible_mandis"]:

            assert (
                mandi["coordinate_verification_status"]
                == "VERIFIED"
            )

            assert (
                mandi["straight_line_distance_km"]
                <= max_distance_km + 1.001
            )

    print("\nALL CANDIDATE FILTER CHECKS PASSED")


if __name__ == "__main__":
    main()
