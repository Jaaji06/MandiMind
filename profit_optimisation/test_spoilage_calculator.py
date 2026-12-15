
from math import isclose

from .spoilage_calculator import calculate_total_spoilage


def main():

    print("\nCOMBINED SPOILAGE TEST")
    print("----------------------")

    quantity = 100
    existing_rate = 0.02
    daily_rate = 0.02

    print("Original quantity:", quantity, "quintals")
    print("Existing spoilage:", existing_rate * 100, "%")
    print("Daily spoilage:", daily_rate * 100, "%")

    for days in range(8):

        total_spoilage = calculate_total_spoilage(
            existing_spoilage_rate=existing_rate,
            daily_spoilage_rate=daily_rate,
            storage_days=days
        )

        saleable_quantity = quantity * (1 - total_spoilage)

        print(
            "Day:", days,
            "| Total spoilage:",
            round(total_spoilage * 100, 2), "%",
            "| Saleable quantity:",
            round(saleable_quantity, 2), "quintals"
        )

    print("\nEDGE CASE TESTING")
    print("-----------------")

    # Test 1: Immediate selling
    assert isclose(
        calculate_total_spoilage(0.02, 0.02, 0),
        0.02
    )
    print("Test 1: Immediate selling - PASSED")

    # Test 2: No existing spoilage
    assert isclose(
        calculate_total_spoilage(0, 0.02, 5),
        1 - 0.98 ** 5
    )
    print("Test 2: No existing spoilage - PASSED")

    # Test 3: No daily spoilage
    assert isclose(
        calculate_total_spoilage(0.02, 0, 5),
        0.02
    )
    print("Test 3: No daily spoilage - PASSED")

    # Test 4: Complete existing spoilage
    assert isclose(
        calculate_total_spoilage(1, 0.02, 5),
        1
    )
    print("Test 4: Complete existing spoilage - PASSED")

    # Test 5: No spoilage at all
    assert isclose(
        calculate_total_spoilage(0, 0, 5),
        0
    )
    print("Test 5: No spoilage - PASSED")

    # Test 6: Numerical accuracy
    assert isclose(
        calculate_total_spoilage(0.02, 0.02, 5),
        1 - 0.98 ** 6
    )
    print("Test 6: Numerical accuracy - PASSED")

    # Test 7: Invalid input rejection
    invalid_inputs = [
        (-0.1, 0.02, 5),
        (1.2, 0.02, 5),
        (0.02, -0.1, 5),
        (0.02, 1.2, 5),
        (0.02, 0.02, -1),
        (float("nan"), 0.02, 5)
    ]

    for parameters in invalid_inputs:
        try:
            calculate_total_spoilage(*parameters)
        except ValueError:
            continue

        raise AssertionError(
            f"Invalid input accepted: {parameters}"
        )

    print("Test 7: Invalid input rejection - PASSED")

    print("\nALL COMBINED SPOILAGE TESTS PASSED")


if __name__ == "__main__":
    main()
