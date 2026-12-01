
# cost_calculator.py

# This function checks that the given value is valid.
# All costs, quantities, distances and days must be non-negative.

def validate_value(value, name):

    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise ValueError(name + " must be a number.")

    if value < 0:
        raise ValueError(name + " cannot be negative.")


# 1. Calculate transportation cost

def calculate_transport_cost(distance_km, fixed_charge, cost_per_km):

    validate_value(distance_km, "Distance")
    validate_value(fixed_charge, "Fixed transport charge")
    validate_value(cost_per_km, "Cost per km")

    transport_cost = fixed_charge + (distance_km * cost_per_km)

    return transport_cost


# 2. Calculate storage cost

def calculate_storage_cost(quantity_quintals, storage_days,
                           cost_per_quintal_per_day):

    validate_value(quantity_quintals, "Quantity")
    validate_value(storage_days, "Storage days")
    validate_value(cost_per_quintal_per_day, "Storage rate")

    storage_cost = (
        quantity_quintals *
        storage_days *
        cost_per_quintal_per_day
    )

    return storage_cost


# 3. Calculate loading and unloading cost

def calculate_handling_cost(quantity_quintals,
                            handling_cost_per_quintal):

    validate_value(quantity_quintals, "Quantity")
    validate_value(handling_cost_per_quintal, "Handling rate")

    handling_cost = quantity_quintals * handling_cost_per_quintal

    return handling_cost


# 4. Calculate all expenses together

def calculate_total_costs(
    distance_km,
    quantity_quintals,
    storage_days,
    fixed_transport_charge,
    transport_cost_per_km,
    storage_cost_per_quintal_per_day,
    handling_cost_per_quintal,
    other_costs=0
):

    transport = calculate_transport_cost(
        distance_km,
        fixed_transport_charge,
        transport_cost_per_km
    )

    storage = calculate_storage_cost(
        quantity_quintals,
        storage_days,
        storage_cost_per_quintal_per_day
    )

    handling = calculate_handling_cost(
        quantity_quintals,
        handling_cost_per_quintal
    )

    validate_value(other_costs, "Other expenses")

    total = transport + storage + handling + other_costs

    return {
        "transport_cost": transport,
        "storage_cost": storage,
        "handling_cost": handling,
        "other_costs": other_costs,
        "total_cost": total
    }


# Test the calculator when this file is run directly

if __name__ == "__main__":

    result = calculate_total_costs(
        distance_km=25,
        quantity_quintals=100,
        storage_days=2,
        fixed_transport_charge=500,
        transport_cost_per_km=15,
        storage_cost_per_quintal_per_day=3,
        handling_cost_per_quintal=5,
        other_costs=100
    )

    print("COST CALCULATION")
    print("----------------")

    for cost_name, amount in result.items():
        print(cost_name, ":", amount)
