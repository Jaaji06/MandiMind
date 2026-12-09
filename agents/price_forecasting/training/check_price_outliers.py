
import pandas as pd

PATH = (
    "agents/price_forecasting/eda_outputs/"
    "selected_crop_market_series.csv"
)

df = pd.read_csv(PATH)
df["arrival_date"] = pd.to_datetime(df["arrival_date"])
df = df.sort_values("arrival_date").reset_index(drop=True)

df["price_change"] = df["modal_price"].diff()
df["percentage_change"] = df["modal_price"].pct_change() * 100

# Identify observations with unusually large changes.
suspicious = df[
    df["percentage_change"].abs() >= 30
].copy()

print("\nTOTAL OBSERVATIONS:", len(df))
print("LARGE PRICE CHANGES:", len(suspicious))

print("\nLARGEST PRICE CHANGES:\n")

print(
    suspicious[
        [
            "arrival_date",
            "modal_price",
            "price_change",
            "percentage_change"
        ]
    ]
    .sort_values(
        "percentage_change",
        key=lambda x: x.abs(),
        ascending=False
    )
    .head(25)
    .to_string(index=False)
)
