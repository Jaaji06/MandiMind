
import pandas as pd

DATA_PATH = (
    "agents/price_forecasting/eda_outputs/"
    "selected_crop_market_series.csv"
)

df = pd.read_csv(DATA_PATH)
df["arrival_date"] = pd.to_datetime(df["arrival_date"])
df = df.sort_values("arrival_date").reset_index(drop=True)

initial_train_size = int(len(df) * 0.60)
validation_size = 30
step_size = 30

selected_folds = [7, 9, 12, 20, 26, 23]

for fold in selected_folds:

    start = initial_train_size + (fold - 1) * step_size
    end = start + validation_size

    train_last = df.iloc[start - 1]
    test = df.iloc[start:end].copy()

    # Include the last training observation to detect
    # a sudden price change at the start of validation.
    combined = pd.concat(
        [df.iloc[[start - 1]], test]
    ).copy()

    combined["price_change"] = combined["modal_price"].diff()
    combined["percentage_change"] = (
        combined["modal_price"].pct_change() * 100
    )

    print(f"\n{'=' * 55}")
    print(f"FOLD {fold}")
    print(f"{'=' * 55}")

    print("Last training date:", train_last["arrival_date"])
    print("Last training price:", train_last["modal_price"])

    print(
        "Validation period:",
        test["arrival_date"].min(),
        "to",
        test["arrival_date"].max()
    )

    print("\nLargest absolute price movements:")

    movements = combined.iloc[1:].copy()
    movements["absolute_change"] = (
        movements["price_change"].abs()
    )

    print(
        movements.nlargest(5, "absolute_change")[
            [
                "arrival_date",
                "modal_price",
                "price_change",
                "percentage_change"
            ]
        ].round(2).to_string(index=False)
    )

    print("\nHighest and lowest validation prices:")

    print(
        pd.concat([
            test.nsmallest(3, "modal_price"),
            test.nlargest(3, "modal_price")
        ])[["arrival_date", "modal_price"]]
        .sort_values("arrival_date")
        .to_string(index=False)
    )
