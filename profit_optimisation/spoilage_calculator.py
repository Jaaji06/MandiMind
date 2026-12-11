
# spoilage_calculator.py

from math import isfinite


def calculate_cumulative_spoilage(
    daily_spoilage_rate,
    storage_days
):
    """
    Calculate cumulative spoilage over multiple storage days.

    daily_spoilage_rate:
        Fraction of remaining produce lost each day.
        Example: 0.02 represents 2% daily spoilage.

    storage_days:
        Number of calendar days before selling.
    """

    # Validate daily spoilage rate
    if (
        isinstance(daily_spoilage_rate, bool)
        or not isinstance(daily_spoilage_rate, (int, float))
        or not isfinite(daily_spoilage_rate)
    ):
        raise ValueError(
            "Daily spoilage rate must be a finite number."
        )

    if not 0 <= daily_spoilage_rate <= 1:
        raise ValueError(
            "Daily spoilage rate must be between 0 and 1."
        )

    # Validate storage duration
    if (
        isinstance(storage_days, bool)
        or not isinstance(storage_days, int)
        or storage_days < 0
    ):
        raise ValueError(
            "Storage days must be a non-negative integer."
        )

    # No additional spoilage without storage
    if storage_days == 0:
        return 0.0

    # Calculate remaining fraction
    remaining_fraction = (
        (1 - daily_spoilage_rate) ** storage_days
    )

    # Convert remaining fraction into spoilage fraction
    cumulative_spoilage = 1 - remaining_fraction

    return cumulative_spoilage


def calculate_total_spoilage(
    existing_spoilage_rate,
    daily_spoilage_rate,
    storage_days
):
    """
    Combine existing crop damage with additional
    spoilage during storage.

    All spoilage rates are fractions between 0 and 1.
    """

    if (
        isinstance(existing_spoilage_rate, bool)
        or not isinstance(existing_spoilage_rate, (int, float))
        or not isfinite(existing_spoilage_rate)
    ):
        raise ValueError(
            "Existing spoilage rate must be a finite number."
        )

    if not 0 <= existing_spoilage_rate <= 1:
        raise ValueError(
            "Existing spoilage rate must be between 0 and 1."
        )

    storage_spoilage = calculate_cumulative_spoilage(
        daily_spoilage_rate=daily_spoilage_rate,
        storage_days=storage_days
    )

    remaining_fraction = (
        (1 - existing_spoilage_rate)
        * (1 - storage_spoilage)
    )

    total_spoilage = 1 - remaining_fraction

    return total_spoilage


# Independent testing
if __name__ == "__main__":

    quantity = 100
    daily_rate = 0.02

    print("\nDATE-DEPENDENT SPOILAGE TEST")
    print("----------------------------")

    print("Original quantity:", quantity, "quintals")
    print("Daily spoilage rate:", daily_rate * 100, "%")

    for days in range(8):

        spoilage = calculate_cumulative_spoilage(
            daily_spoilage_rate=daily_rate,
            storage_days=days
        )

        saleable_quantity = quantity * (1 - spoilage)

        print(
            "Day:", days,
            "| Total spoilage:", round(spoilage * 100, 2), "%",
            "| Saleable quantity:",
            round(saleable_quantity, 2), "quintals"
        )
