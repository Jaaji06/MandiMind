
import pandas as pd

DATA_PATH = (
    "agents/price_forecasting/eda_outputs/"
    "selected_crop_market_series.csv"
)

df = pd.read_csv(DATA_PATH)
df["arrival_date"] = pd.to_datetime(df["arrival_date"])
df = df.sort_values("arrival_date").reset_index(drop=True)

prices = df["modal_price"]

initial_train_size = int(len(prices) * 0.60)
validation_size = 30
step_size = 30

selected_folds = [7, 9, 12, 20, 26, 23, 16]

for fold in selected_folds:
    start = initial_train_size + (fold - 1) * step_size
    end = start + validation_size

    test = df.iloc[start:end]

    print(f"\n========== FOLD {fold} ==========")
    print("Date range:", test["arrival_date"].min(),
          "to", test["arrival_date"].max())
    print("First price:", test["modal_price"].iloc[0])
    print("Last price:", test["modal_price"].iloc[-1])
    print("Minimum price:", test["modal_price"].min())
    print("Maximum price:", test["modal_price"].max())
    print("Average price:", round(test["modal_price"].mean(), 2))
