
import pandas as pd

PATH = "market_intelligence/data/combined_mandi_master.csv"

df = pd.read_csv(PATH)

df.columns = df.columns.str.strip().str.lower()

df["arrival_date"] = pd.to_datetime(
    df["arrival_date"],
    format="mixed",
    errors="coerce"
)

# Standardise market names
df["market"] = (
    df["market"]
    .astype(str)
    .str.strip()
    .str.replace(r"\s+APMC$", "", regex=True, case=False)
)

df["commodity"] = df["commodity"].astype(str).str.strip()

dates_to_check = [
    "2025-05-26",
    "2025-05-27",
    "2025-05-28",
    "2025-05-29",
    "2024-06-16",
    "2024-06-17",
    "2024-06-18",
    "2024-07-23",
    "2024-07-25",
    "2024-07-30"
]

for date in dates_to_check:
    date = pd.Timestamp(date)

    result = df[
        (df["commodity"].str.lower() == "tomato") &
        (df["market"].str.lower() == "kolar") &
        (df["arrival_date"] == date)
    ]

    print(f"\nDate: {date.date()}")

    if result.empty:
        print("No matching record found")
    else:
        print(
            result[
                [
                    "commodity",
                    "district",
                    "market",
                    "arrival_date",
                    "min_price",
                    "max_price",
                    "modal_price"
                ]
            ].to_string(index=False)
        )
