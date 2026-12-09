
import pandas as pd
from pathlib import Path

DATA_PATH = (
    Path(__file__).resolve().parent
    / "market_intelligence"
    / "data"
    / "combined_mandi_master.csv"
)

df = pd.read_csv(DATA_PATH)

print("PANDAS VERSION:", pd.__version__)
print("TOTAL ROWS:", len(df))

# Keep original date values before converting anything.
raw_dates = df["Arrival_Date"].astype("string").str.strip()

print("\n1. FIRST 20 RAW DATE VALUES")
print(raw_dates.head(20).to_string(index=False))

print("\n2. MOST COMMON RAW DATE VALUES")
print(raw_dates.value_counts().head(20))

# Test the previous parsing method.
parsed_standard = pd.to_datetime(
    raw_dates,
    errors="coerce",
    dayfirst=True
)

print("\n3. PREVIOUS PARSING METHOD")
print("Successfully parsed:", parsed_standard.notna().sum())
print("Failed:", parsed_standard.isna().sum())

# Test mixed date formats.
parsed_mixed = pd.to_datetime(
    raw_dates,
    errors="coerce",
    format="mixed",
    dayfirst=True
)

print("\n4. MIXED FORMAT PARSING")
print("Successfully parsed:", parsed_mixed.notna().sum())
print("Failed:", parsed_mixed.isna().sum())

# Compare without dayfirst.
parsed_mixed_false = pd.to_datetime(
    raw_dates,
    errors="coerce",
    format="mixed",
    dayfirst=False
)

print("\n5. MIXED FORMAT WITHOUT DAYFIRST")
print("Successfully parsed:", parsed_mixed_false.notna().sum())
print("Failed:", parsed_mixed_false.isna().sum())

# Show examples that failed mixed parsing.
failed = raw_dates[parsed_mixed.isna()]

print("\n6. EXAMPLES THAT STILL FAIL")
print(failed.head(50).to_string(index=False))

# Check whether date values have different formats.
print("\n7. RAW DATE STRING LENGTHS")
print(raw_dates.str.len().value_counts().head(20))

print("\nDIAGNOSTIC COMPLETED")
