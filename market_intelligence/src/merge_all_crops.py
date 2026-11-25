import glob
import os
import pandas as pd

# Automatically locate the market_intelligence folder where this script lives
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW_DIR = os.path.join(BASE_DIR, "raw_data")
DATA_DIR = os.path.join(BASE_DIR, "data")

# Grab all CSV (or Excel) files inside raw_data
all_files = glob.glob(os.path.join(RAW_DIR, "*.csv")) + glob.glob(os.path.join(RAW_DIR, "*.xlsx"))
print(f"Looking in: {RAW_DIR}")
print(f"Found {len(all_files)} files. Combining all crops and districts...")

if len(all_files) == 0:
    raise FileNotFoundError(f"No CSV files found in {RAW_DIR}. Move your CSV files into that exact folder!")

df_list = [pd.read_csv(f) if f.endswith(".csv") else pd.read_excel(f) for f in all_files]
df = pd.concat(df_list, ignore_index=True)

# Clean extra spaces from column headers
df.columns = df.columns.str.strip()

# 2. Standardize Crop Names (keeps ALL crops, fixes capitalization/spaces)
df["Commodity"] = df["Commodity"].astype(str).str.strip().str.title()

# 3. Merge old and new spellings of the SAME district into one single name
DISTRICT_MERGE_MAP = {
    "Shimoga": "Shivamogga",
    "Bangalore": "Bengaluru",
    "Bangalore Rural": "Bengaluru",
    "Bangalore Urban": "Bengaluru",
    "Mysore": "Mysuru",
    "Belgaum": "Belagavi",
    "Dharwad": "Hubballi",
    "Hubli": "Hubballi",
    "Bijapur": "Vijayapura"
}
df["District"] = (
    df["District"]
    .astype(str)
    .str.strip()
    .str.title()
    .replace(DISTRICT_MERGE_MAP)
)

# 4. Fix Dates (DD/MM/YYYY -> standard YYYY-MM-DD) & keep 2024–2026
df["Arrival_Date"] = pd.to_datetime(df["Arrival_Date"], dayfirst=True, errors="coerce")
df = df.dropna(subset=["Arrival_Date"])
df = df[df["Arrival_Date"] >= "2024-01-01"].copy()

# 5. Convert prices to real numbers & drop rows with missing Modal_Price
price_cols = ["Min_Price", "Max_Price", "Modal_Price"]
for col in price_cols:
    df[col] = pd.to_numeric(df[col], errors="coerce")
# 5. Convert prices to real numbers & fix 0s in Min/Max Price
price_cols = ["Min_Price", "Max_Price", "Modal_Price"]
for col in price_cols:
    df[col] = pd.to_numeric(df[col], errors="coerce")
    # Treat 0 or negative values as missing so they get fixed properly
    df.loc[df[col] <= 0, col] = None

df = df.dropna(subset=["Modal_Price"])
df["Min_Price"] = df["Min_Price"].fillna(df["Modal_Price"])
df["Max_Price"] = df["Max_Price"].fillna(df["Modal_Price"])
df = df.dropna(subset=["Modal_Price"])
# If Min or Max price is blank on an auction day, fill it with that day's Modal_Price
df["Min_Price"] = df["Min_Price"].fillna(df["Modal_Price"])
df["Max_Price"] = df["Max_Price"].fillna(df["Modal_Price"])

# Clean Market names (remove extra spaces and duplicate "APMC" suffixes if needed)
df["Market"] = df["Market"].astype(str).str.strip().str.title()

# 6. Combine rows from the two portal files per (Crop, District, Market, Date)
clean_df = (
    df.groupby(["Commodity", "District", "Market", "Arrival_Date"], as_index=False)
    .agg({
        "Min_Price": "min",
        "Max_Price": "max",
        "Modal_Price": "median"
    })
)

# 7. Sort neatly by Crop -> District -> Market -> Date
clean_df = clean_df.sort_values(
    ["Commodity", "District", "Market", "Arrival_Date"]
).reset_index(drop=True)

# 8. Save to one master CSV file
os.makedirs(DATA_DIR, exist_ok=True)
output_path = os.path.join(DATA_DIR, "combined_mandi_master.csv")
clean_df.to_csv(output_path, index=False)

print(f"\nDONE! Saved {len(clean_df)} real auction records to {output_path}")
print("\nDistricts in final file:", sorted(clean_df["District"].unique()))
print("Crops in final file:", sorted(clean_df["Commodity"].unique()))
print("\nMissing values left (should all be 0):")
print(clean_df.isnull().sum())