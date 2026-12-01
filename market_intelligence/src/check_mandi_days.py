import os
import re
import pandas as pd

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MASTER_CSV = os.path.join(BASE_DIR, "data", "combined_mandi_master.csv")
OPERATING_DAYS_CSV = os.path.join(BASE_DIR, "data", "mandi_operating_days.csv")

DISTRICT_MAP = {
    "Bangalore": "Bengaluru",
    "Bangalore Rural": "Bengaluru",
    "Bangalore Urban": "Bengaluru",
    "Bengaluru Rural": "Bengaluru",
    "Bengaluru South": "Bengaluru",
    "Mysore": "Mysuru",
    "Shimoga": "Shivamogga",
    "Shimogga": "Shivamogga",
    "Belgaum": "Belagavi",
    "Dharwad": "Hubballi",
    "Hubli": "Hubballi",
    "Bijapur": "Vijayapura",
    "Davangere": "Davanagere",
}

MARKET_REPLACEMENTS = [
    (r"\bBangalore\b", "Bengaluru"),
    (r"\bMysore\b", "Mysuru"),
    (r"\bShimogga\b|\bShimoga\b", "Shivamogga"),
    (r"\bBelgaum\b", "Belagavi"),
    (r"\bBijapur\b", "Vijayapura"),
    (r"\bDharwar\b", "Dharwad"),
    (r"\bHubli\b", "Hubballi"),
    (r"Binny Mill\s*\(Ff?&V\),?\s*Bengaluru", "Binny Mill (F&V) Bengaluru"),
    (r"\bChannapatana\b", "Channapatna"),
    (r"\bDoddaballa Pur\b", "Doddaballapur"),
    (r"\bHarappana Halli\b", "Harappanahalli"),
    (r"\bPiriya Pattana\b", "Periyapatna"),
    (r"\bBhagepalli\b", "Bagepalli"),
    (r"\bGowribidanoor\b", "Gauribidanur"),
    (r"\bMulabagilu\b", "Mulbagal"),
    (r"\bKalagategi\b", "Kalaghatagi"),
    (r"\bShiggauv\b|\bShiggoan\b", "Shiggaon"),
    (r"\bTheertahalli\b", "Thirthahalli"),
    (r"\bHosanagara\b", "Hosanagar"),
    (r"\bSoundati\b", "Savadatti"),
    (r"\bRamdurga\b", "Ramdurg"),
    (r"\bMundaragi\b", "Mundargi"),
    (r"\bNargunda\b", "Nargund"),
    (r"\bRona\b", "Ron"),
    (r"\bHanagal\b", "Hangal"),
    (r"\bChickkaballapura\b", "Chikkaballapur"),
    (r"\bBangarpet\b", "Bangarapet"),
    (r"\bK\.R\.Nagar\b", "K.R. Nagar"),
]

# Custom unification rules
UNIFIED_MARKET_MAP = {
    ("Bengaluru", "Bengaluru APMC"): "Yeshwanthpur APMC",
    ("Hubballi", "Hubballi APMC"): "Amaragol APMC",
    ("Hubballi", "Hubballi (Amaragol) APMC"): "Amaragol APMC",
    ("Mysuru", "Mysuru APMC"): "Bandipalya APMC",
    ("Mysuru", "Mysuru (Bandipalya) APMC"): "Bandipalya APMC",
    ("Shivamogga", "Sagar(Hosanagar) APMC"): "Hosanagar APMC",
    ("Shivamogga", "Shivamogga(Thirthahalli) APMC"): "Thirthahalli APMC",
}

CHIKKABALLAPUR_MARKETS = {
    "Bagepalli APMC",
    "Chikkaballapur APMC",
    "Chintamani APMC",
    "Gauribidanur APMC",
}


def clean_district(d: str) -> str:
    s = " ".join(str(d).strip().split()).title()
    return DISTRICT_MAP.get(s, s)


def clean_market_name(m: str) -> str:
    s = " ".join(str(m).strip().split()).title()
    s = re.sub(r"^Apmc\s+", "", s, flags=re.IGNORECASE)
    s = re.sub(r"\s+Apmc$", "", s, flags=re.IGNORECASE).strip()
    for pattern, repl in MARKET_REPLACEMENTS:
        s = re.sub(pattern, repl, s, flags=re.IGNORECASE)
    s = " ".join(s.split()).strip()
    return f"{s} APMC"


def standardize_and_rebuild():
    # 1. Clean combined_mandi_master.csv so master prices and operating days match 100%
    master_df = pd.read_csv(MASTER_CSV)
    master_df["District"] = master_df["District"].apply(clean_district)
    master_df["Market"] = master_df["Market"].apply(clean_market_name)
    master_df.loc[master_df["Market"].isin(CHIKKABALLAPUR_MARKETS), "District"] = "Chikkaballapur"

    master_df["Market"] = master_df.apply(
        lambda r: UNIFIED_MARKET_MAP.get((r["District"], r["Market"]), r["Market"]),
        axis=1,
    )

    master_df = (
        master_df.groupby(["Commodity", "District", "Market", "Arrival_Date"], as_index=False)
        .agg({"Min_Price": "min", "Max_Price": "max", "Modal_Price": "median"})
        .sort_values(["Commodity", "District", "Market", "Arrival_Date"])
        .reset_index(drop=True)
    )
    master_df.to_csv(MASTER_CSV, index=False)
    print(f"Updated {MASTER_CSV}: {len(master_df)} unified rows.")

    # 2. Rebuild mandi_operating_days.csv from the unified master data
    master_df["Arrival_Date"] = pd.to_datetime(master_df["Arrival_Date"])
    master_df["Day_Name"] = master_df["Arrival_Date"].dt.day_name()
    days_order = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]

    counts = (
        master_df.groupby(["District", "Market", "Day_Name"])
        .size()
        .unstack(fill_value=0)
        .reindex(columns=days_order, fill_value=0)
    )

    rows = []
    for (district, market), row in counts.iterrows():
        rows.append({
            "district": district,
            "mandi_name": market,
            "mon": "Yes" if row["Monday"] > 0 else "No",
            "tue": "Yes" if row["Tuesday"] > 0 else "No",
            "wed": "Yes" if row["Wednesday"] > 0 else "No",
            "thu": "Yes" if row["Thursday"] > 0 else "No",
            "fri": "Yes" if row["Friday"] > 0 else "No",
            "sat": "Yes" if row["Saturday"] > 0 else "No",
            "sun": "Yes" if row["Sunday"] > 0 else "No",
            "source": "AGMARKNET 2020-2026 Auction Pattern",
            "verification_status": "provisional",
        })

    out_df = pd.DataFrame(rows).sort_values(["district", "mandi_name"]).reset_index(drop=True)
    out_df.to_csv(OPERATING_DAYS_CSV, index=False)
    print(f"Saved {len(out_df)} unique mandis to {OPERATING_DAYS_CSV}!")


if __name__ == "__main__":
    # Protected so manual edits in mandi_operating_days.csv are never overwritten
    print("check_mandi_days.py loaded cleanly (helper mappings active).")