
# profit_calculator.py

from .cost_calculator import calculate_total_costs


# Calculate the farmer's net profit

def calculate_net_profit(
    quantity_quintals,
    selling_price_per_quintal,
    spoilage_rate,
    total_costs
):

    # Validate input values
    if quantity_quintals < 0:
        raise ValueError("Quantity cannot be negative.")

    if selling_price_per_quintal < 0:
        raise ValueError("Selling price cannot be negative.")

    if not 0 <= spoilage_rate <= 1:
        raise ValueError("Spoilage rate must be between 0 and 1.")

    # Calculate quantity remaining after spoilage
    saleable_quantity = quantity_quintals * (1 - spoilage_rate)

    # Calculate total revenue
    revenue = saleable_quantity * selling_price_per_quintal

    # Get total expenses from cost calculator
    expenses = total_costs["total_cost"]

    # Calculate final profit
    net_profit = revenue - expenses

    return {
        "original_quantity": quantity_quintals,
        "saleable_quantity": saleable_quantity,
        "selling_price": selling_price_per_quintal,
        "total_revenue": revenue,
        "total_expenses": expenses,
        "net_profit": net_profit
    }


# Test the profit calculator

if __name__ == "__main__":

    # Sample farmer and mandi details
    quantity = 100
    selling_price = 2200
    spoilage = 0.05

    # Calculate expenses using our previous file
    costs = calculate_total_costs(
        distance_km=25,
        quantity_quintals=quantity,
        storage_days=2,
        fixed_transport_charge=500,
        transport_cost_per_km=15,
        storage_cost_per_quintal_per_day=3,
        handling_cost_per_quintal=5,
        other_costs=100
    )

    # Calculate profit
    result = calculate_net_profit(
        quantity,
        selling_price,
        spoilage,
        costs
    )

    print("\nPROFIT CALCULATION")
    print("------------------")

    for key, value in result.items():
        print(key, ":", round(value, 2))
