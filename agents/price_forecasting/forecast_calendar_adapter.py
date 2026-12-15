"""
Calendar adapter for Member 2 forecasting and risk assessment.

Uses Member 1's mandi operating-day schedule and holiday CSV.
The operating-day entries are currently provisional; calendar outputs
must be treated as estimates until verified.
"""
from functools import lru_cache
from pathlib import Path
import sys
from datetime import date, datetime, timedelta

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[2]
MARKET_INTELLIGENCE_DIR = PROJECT_ROOT / "market_intelligence"
OPERATING_DAYS_CSV = MARKET_INTELLIGENCE_DIR / "data" / "mandi_operating_days.csv"
HOLIDAYS_CSV = MARKET_INTELLIGENCE_DIR / "data" / "mandi_holidays.csv"

# Ensure direct execution from the forecasting folder can import the project.
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from market_intelligence.src.mandi_calendar import get_mandi_operating_days


# Legacy Member 2 market name -> (calendar district, calendar mandi,
# canonical market name in the current master dataset).



MARKET_MAP = {
    # Existing mappings
    "shimoga": ("Shivamogga", "Shivamogga APMC", "Shivamogga"),
    "shivamogga": ("Shivamogga", "Shivamogga APMC", "Shivamogga"),

    "chitradurga": ("Chitradurga", "Chitradurga APMC", "Chitradurga"),
    "channagiri": ("Davanagere", "Channagiri APMC", "Channagiri"),

    "ramanagara": ("Bengaluru", "Ramanagara APMC", "Ramanagara"),
    "kolar": ("Kolar", "Kolar APMC", "Kolar"),

    "bangarpet": ("Kolar", "Bangarapet APMC", "Bangarapet"),
    "bangarapet": ("Kolar", "Bangarapet APMC", "Bangarapet"),

    "gadag": ("Gadag", "Gadag APMC", "Gadag"),
    "laxmeshwar": ("Gadag", "Laxmeshwar APMC", "Laxmeshwar"),

    "rona": ("Gadag", "Ron APMC", "Ron"),
    "ron": ("Gadag", "Ron APMC", "Ron"),

    "chickkaballapura": (
        "Chikkaballapur", "Chikkaballapur APMC", "Chikkaballapur"
    ),
    "chikkaballapura": (
        "Chikkaballapur", "Chikkaballapur APMC", "Chikkaballapur"
    ),
    "chikkaballapur": (
        "Chikkaballapur", "Chikkaballapur APMC", "Chikkaballapur"
    ),

    "mysore (bandipalya)": (
        "Mysuru", "Bandipalya APMC", "Bandipalya"
    ),
    "mysuru (bandipalya)": (
        "Mysuru", "Bandipalya APMC", "Bandipalya"
    ),
    "bandipalya": (
        "Mysuru", "Bandipalya APMC", "Bandipalya"
    ),

    "bangalore": (
        "Bengaluru", "Yeshwanthpur APMC", "Yeshwanthpur"
    ),
    "yeshwanthpur": (
        "Bengaluru", "Yeshwanthpur APMC", "Yeshwanthpur"
    ),

    "nargunda": ("Gadag", "Nargund APMC", "Nargund"),
    "nargund": ("Gadag", "Nargund APMC", "Nargund"),

    "annigeri": ("Hubballi", "Annigeri APMC", "Annigeri"),

    "hubli (amaragol)": (
        "Hubballi", "Amaragol APMC", "Amaragol"
    ),
    "amaragol": (
        "Hubballi", "Amaragol APMC", "Amaragol"
    ),

    "byadagi": ("Haveri", "Byadagi APMC", "Byadagi"),

    "chintamani": (
        "Chikkaballapur", "Chintamani APMC", "Chintamani"
    ),

    "davangere": ("Davanagere", "Davangere APMC", "Davangere"),

    "mundaragi": ("Gadag", "Mundargi APMC", "Mundargi"),
    "mundargi": ("Gadag", "Mundargi APMC", "Mundargi"),
    
    # Additional markets: mapped using operating-days CSV.
    # Operating schedules remain provisional and require verification.
    
    "bhadravathi": (
        "Shivamogga", "Bhadravathi APMC", "Bhadravathi"
    ),
    "holalkere": (
        "Chitradurga", "Holalkere APMC", "Holalkere"
    ),
    "honnali": (
        "Davanagere", "Honnali APMC", "Honnali"
    ),
    "sagar": (
        "Shivamogga", "Sagar APMC", "Sagar"
    ),
    "thirthahalli": (
        "Shivamogga", "Thirthahalli APMC", "Thirthahalli"
    ),
    "binny mill (f&v) bengaluru": (
        "Bengaluru",
        "Binny Mill (F&V) Bengaluru APMC",
        "Binny Mill (F&V) Bengaluru"
    ),
    "doddaballapur": (
        "Bengaluru", "Doddaballapur APMC", "Doddaballapur"
    ),
    "gauribidanur": (
        "Chikkaballapur", "Gauribidanur APMC", "Gauribidanur"
    ),
    "malur": (
        "Kolar", "Malur APMC", "Malur"
    ),
    "t. narasipura": (
        "Mysuru", "T. Narasipura APMC", "T. Narasipura"
    ),
    "dharwad": (
        "Hubballi", "Dharwad APMC", "Dharwad"
    ),
    "challakere": (
        "Chitradurga", "Challakere APMC", "Challakere"
    ),
    "hangal": (
        "Haveri", "Hangal APMC", "Hangal"
    ),
    "harappanahalli": (
        "Davanagere", "Harappanahalli APMC", "Harappanahalli"
    ),
    "harihara": (
        "Davanagere", "Harihara APMC", "Harihara"
    ),
    "haveri": (
        "Haveri", "Haveri APMC", "Haveri"
    ),
    "hirekerur": (
        "Haveri", "Hirekerur APMC", "Hirekerur"
    ),
    "kalaghatagi": (
        "Hubballi", "Kalaghatagi APMC", "Kalaghatagi"
    ),
    "periyapatna": (
        "Mysuru", "Periyapatna APMC", "Periyapatna"
    ),
    "ranebennur": (
        "Haveri", "Ranebennur APMC", "Ranebennur"
    ),
    "savanur": (
        "Haveri", "Savanur APMC", "Savanur"
    ),
    "shiggaon": (
        "Haveri", "Shiggaon APMC", "Shiggaon"
    ),
    "shikaripura": (
        "Shivamogga", "Shikaripura APMC", "Shikaripura"
    ),
    "sorabha": (
        "Shivamogga", "Sorabha APMC", "Sorabha"
    ),
    "bagepalli": (
        "Chikkaballapur", "Bagepalli APMC", "Bagepalli"
    ),
    "channapatna": (
        "Bengaluru", "Channapatna APMC", "Channapatna"
    ),
    "hunsur": (
        "Mysuru", "Hunsur APMC", "Hunsur"
    ),
    "kanakapura": (
        "Bengaluru", "Kanakapura APMC", "Kanakapura"
    ),
    "mulbagal": (
        "Kolar", "Mulbagal APMC", "Mulbagal"
    ),
    "nanjangud": (
        "Mysuru", "Nanjangud APMC", "Nanjangud"
    ),
    "santhesargur": (
        "Mysuru", "Santhesargur APMC", "Santhesargur"
    ),
    "srinivasapur": (
        "Kolar", "Srinivasapur APMC", "Srinivasapur"
    ),
}



def _normalise_market_name(value):
    value = str(value).strip().lower()
    value = " ".join(value.split())
    if value.endswith(" apmc"):
        value = value[:-5].strip()
    return value


def _exact_schedule(market_name):
    """Resolve only unique existing schedule names. Preserve explicit aliases."""
    import csv
    key = _normalise_market_name(market_name)
    with OPERATING_DAYS_CSV.open(encoding="utf-8-sig", newline="") as stream:
        matches = [(r["district"].strip(),r["mandi_name"].strip())
                   for r in csv.DictReader(stream)
                   if _normalise_market_name(r["mandi_name"]) == key]
    if len(matches) != 1:
        raise ValueError(f"Missing or ambiguous calendar for {market_name!r}")
    return matches[0]


def get_calendar_identity(market_name):
    """Return (district, canonical mandi_name) for a Member 2 market."""
    key = _normalise_market_name(market_name)
    if key not in MARKET_MAP:
        return _exact_schedule(market_name)
    district, mandi_name, _ = MARKET_MAP[key]
    return district, mandi_name


def get_master_market_name(market_name):
    """Return the canonical market name used by Member 1's master CSV."""
    key = _normalise_market_name(market_name)
    if key in MARKET_MAP:
        return MARKET_MAP[key][2]
    # Accept a canonical market name (with or without the APMC suffix).
    return str(market_name).strip()


def _to_date(value):
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    return pd.Timestamp(value).date()


@lru_cache(maxsize=128)
def _calendar_context(district, mandi_name):
    """
    Cache the weekly schedule and closure dates once per mandi.

    get_mandi_operating_days preserves Member 1's trade_days-first rule.
    Holiday dates are parsed explicitly as day/month/year.
    """
    weekdays = frozenset(get_mandi_operating_days(district, mandi_name))

    operating = pd.read_csv(OPERATING_DAYS_CSV, dtype=str)
    operating_match = operating[
        operating["district"].astype(str).str.strip().str.casefold()
        == district.strip().casefold()
    ]
    operating_match = operating_match[
        operating_match["mandi_name"].astype(str).str.strip().str.casefold()
        == mandi_name.strip().casefold()
    ]
    if operating_match.empty:
        raise ValueError(
            f"Calendar row not found for {district} / {mandi_name}"
        )

    status_values = [
        str(v).strip().lower()
        for v in operating_match["verification_status"].dropna()
    ]
    status = (
        "VERIFIED"
        if status_values and all(v == "verified" for v in status_values)
        else "PROVISIONAL"
    )

    closed_dates = set()
    if HOLIDAYS_CSV.exists():
        holidays_df = pd.read_csv(HOLIDAYS_CSV, dtype=str)
        parsed_dates = pd.to_datetime(
            holidays_df["date"], dayfirst=True, errors="coerce"
        ).dt.date
        holidays_df = holidays_df.assign(_parsed_date=parsed_dates)

        district_values = holidays_df["district"].astype(str).str.strip().str.upper()
        mandi_values = holidays_df["mandi_name"].astype(str).str.strip().str.upper()
        closed_values = holidays_df["is_closed"].astype(str).str.strip().str.lower()

        relevant = holidays_df[
            district_values.isin(["ALL", district.strip().upper()])
            & mandi_values.isin(["ALL", mandi_name.strip().upper()])
            & closed_values.eq("yes")
            & holidays_df["_parsed_date"].notna()
        ]

        closed_dates = set(relevant["_parsed_date"].tolist())

        holiday_statuses = [
            str(v).strip().lower()
            for v in relevant["verification_status"].dropna()
        ]
        if not holiday_statuses or not all(v == "verified" for v in holiday_statuses):
            status = "PROVISIONAL"

    return weekdays, frozenset(closed_dates), status


def get_calendar_status(market_name):
    district, mandi_name = get_calendar_identity(market_name)
    return _calendar_context(district, mandi_name)[2]


@lru_cache(maxsize=100000)
def _is_open_cached(district, mandi_name, target_date):
    weekdays, closed_dates, _ = _calendar_context(district, mandi_name)
    return target_date.strftime("%A") in weekdays and target_date not in closed_dates


def is_configured_open_day(market_name, selling_date):
    district, mandi_name = get_calendar_identity(market_name)
    return _is_open_cached(district, mandi_name, _to_date(selling_date))


def get_next_open_selling_dates(market_name, from_date=None, count=7):
    """
    Return the next `count` configured open selling dates after from_date.
    Dates are pandas Timestamps for compatibility with feature generation.
    """
    if count < 1:
        raise ValueError("count must be at least 1")

    district, mandi_name = get_calendar_identity(market_name)
    start = _to_date(from_date if from_date is not None else date.today())

    dates = []
    cursor = start + timedelta(days=1)
    max_days = max(366, count * 14)

    for _ in range(max_days):
        if _is_open_cached(district, mandi_name, cursor):
            dates.append(pd.Timestamp(cursor))
            if len(dates) == count:
                return dates
        cursor += timedelta(days=1)

    raise RuntimeError(
        f"Could not find {count} open selling dates for {mandi_name} "
        f"within {max_days} days after {start}."
    )


def count_expected_sessions_between(market_name, start_date, end_date):
    """
    Count open selling sessions strictly between two observed dates.
    """
    district, mandi_name = get_calendar_identity(market_name)
    start = _to_date(start_date)
    end = _to_date(end_date)

    if end <= start + timedelta(days=1):
        return 0

    count = 0
    cursor = start + timedelta(days=1)
    while cursor < end:
        if _is_open_cached(district, mandi_name, cursor):
            count += 1
        cursor += timedelta(days=1)
    return count


def count_expected_sessions_since(market_name, latest_observation, as_of=None):
    """
    Count configured open sessions after latest_observation through as_of,
    inclusive. For forecasting, as_of=today means today's session is bridged
    if it is configured open; the next returned forecast date is after today.
    """
    latest = _to_date(latest_observation)
    end = _to_date(as_of if as_of is not None else date.today())

    if end <= latest:
        return 0

    return count_expected_sessions_between(
        market_name,
        latest,
        end + timedelta(days=1),
    )


def active_series():
    """Only the deployed catalog determines active crop/market pairs."""
    import csv
    path = Path(__file__).parent / "results/multi_series/multi_series_model_summary.csv"
    with path.open(encoding="utf-8-sig", newline="") as source:
        return list(csv.DictReader(source))


def active_market(commodity, market):
    key = _normalise_market_name(get_master_market_name(market))
    matches = [row["Market"] for row in active_series()
               if row["Commodity"].casefold() == commodity.strip().casefold()
               and _normalise_market_name(get_master_market_name(row["Market"])) == key]
    if len(matches) > 1:
        raise ValueError(f"Ambiguous market: {commodity}, {market}")
    return matches[0] if matches else market
