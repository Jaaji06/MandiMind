import os
from functools import lru_cache
from datetime import date, datetime, timedelta
from typing import Dict, List, Union
import holidays
import pandas as pd

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OPERATING_DAYS_CSV = os.path.join(BASE_DIR, "data", "mandi_operating_days.csv")
HOLIDAYS_CSV = os.path.join(BASE_DIR, "data", "mandi_holidays.csv")

SHORT_TO_FULL = {
    "mon": "Monday",
    "tue": "Tuesday",
    "wed": "Wednesday",
    "thu": "Thursday",
    "fri": "Friday",
    "sat": "Saturday",
    "sun": "Sunday",
}
ALL_DAYS = list(SHORT_TO_FULL.values())

# Auto-loads official Karnataka (IN-KA) government public holidays for any year
KA_GOVT_HOLIDAYS = holidays.country_holidays("IN", subdiv="KA")


@lru_cache(maxsize=1)
def _load_operating_days():
    """Load operating-day data once per process."""
    return pd.read_csv(OPERATING_DAYS_CSV, dtype=str)


@lru_cache(maxsize=1)
def _load_holidays():
    """Load holidays once and parse the CSV's dd/mm/yyyy dates correctly."""
    if not os.path.exists(HOLIDAYS_CSV):
        return pd.DataFrame(
            columns=["date", "district", "mandi_name", "occasion",
                    "is_closed", "source", "verification_status", "date_str"]
        )

    df = pd.read_csv(HOLIDAYS_CSV, dtype=str)
    parsed = pd.to_datetime(
        df["date"], dayfirst=True, errors="coerce"
    )
    df["date_str"] = parsed.dt.strftime("%Y-%m-%d")
    return df


def _parse_date(d: Union[str, date, datetime]) -> date:
    if isinstance(d, datetime):
        return d.date()
    if isinstance(d, date):
        return d
    return pd.to_datetime(str(d).strip()).date()


def get_mandi_operating_days(district: str, mandi_name: str) -> List[str]:
    """Returns the list of active selling/operating weekdays for a mandi."""
    df = _load_operating_days()
    match = df[
        (df["district"].astype(str).str.strip().str.lower() == district.strip().lower())
        & (df["mandi_name"].astype(str).str.strip().str.lower() == mandi_name.strip().lower())
    ]

    if match.empty:
        raise ValueError(f"Mandi '{mandi_name}' in district '{district}' not found in mandi_operating_days.csv")

    row = match.iloc[0]

    trade_val = str(row.get("trade_days", "")).strip()
    if trade_val and trade_val.lower() not in {"not available", "nan", "none"}:
        if trade_val.lower() == "daily":
            return ALL_DAYS.copy()
        parsed = [
            SHORT_TO_FULL[d.strip().lower()]
            for d in trade_val.split(",")
            if d.strip().lower() in SHORT_TO_FULL
        ]
        if parsed:
            return parsed

    return [
        full_day
        for short_col, full_day in SHORT_TO_FULL.items()
        if str(row.get(short_col, "")).strip().lower() == "yes"
    ]


def _get_apmc_closure_reason(district: str, mandi_name: str, target_date: date) -> str:
    """Returns the occasion name if mandi_holidays.csv marks the mandi closed, else ''."""
    holidays_df = _load_holidays()
    if holidays_df.empty:
        return ""
    target_str = target_date.strftime("%Y-%m-%d")

    closed_rows = holidays_df[
        (holidays_df["date_str"] == target_str)
        & (holidays_df["is_closed"].astype(str).str.strip().str.lower() == "yes")
        & (holidays_df["district"].astype(str).str.strip().str.upper().isin(["ALL", district.strip().upper()]))
        & (holidays_df["mandi_name"].astype(str).str.strip().str.upper().isin(["ALL", mandi_name.strip().upper()]))
    ]
    if not closed_rows.empty:
        return str(closed_rows.iloc[0].get("occasion", "APMC Holiday")).strip()
    return ""


def is_mandi_operating_day(
    district: str, mandi_name: str, selling_date: Union[str, date, datetime]
) -> bool:
    """Checks whether a mandi operates on a given date (weekly schedule + APMC holiday check)."""
    target_date = _parse_date(selling_date)
    weekday_name = target_date.strftime("%A")

    if weekday_name not in get_mandi_operating_days(district, mandi_name):
        return False

    if _get_apmc_closure_reason(district, mandi_name, target_date):
        return False

    return True


def get_next_operating_day(
    district: str,
    mandi_name: str,
    from_date: Union[str, date, datetime],
    include_from_date: bool = False,
) -> str:
    """Finds the next expected operating date (YYYY-MM-DD) starting after (or on) from_date."""
    start = _parse_date(from_date)
    if not get_mandi_operating_days(district, mandi_name):
        raise ValueError(f"Mandi '{mandi_name}' in '{district}' has no operating days configured.")

    current = start if include_from_date else start + timedelta(days=1)
    for _ in range(60):
        if is_mandi_operating_day(district, mandi_name, current):
            return current.strftime("%Y-%m-%d")
        current += timedelta(days=1)

    raise RuntimeError(f"No operating day found within 60 days from {start} for {mandi_name}.")


def get_next_7_days_calendar(
    district: str,
    mandi_name: str,
    from_date: Union[str, date, datetime] = None,
) -> Dict:
    """
    Checks the next 7 calendar days + finds the next 7 open trading sessions,
    flagging any Karnataka government public holidays or APMC closures to notify the farmer.
    """
    start = _parse_date(from_date) if from_date else date.today()
    operating_weekdays = get_mandi_operating_days(district, mandi_name)

    calendar_window = []
    farmer_alerts = []

    for offset in range(1, 8):
        d = start + timedelta(days=offset)
        d_str = d.strftime("%Y-%m-%d")
        weekday = d.strftime("%A")

        apmc_closure = _get_apmc_closure_reason(district, mandi_name, d)
        govt_holiday = KA_GOVT_HOLIDAYS.get(d)  # Auto-detected Karnataka govt holiday

        if weekday not in operating_weekdays:
            status = "WEEKLY_OFF"
            is_open = False
            note = f"Regular weekly off ({weekday})"
        elif apmc_closure:
            status = "APMC_CLOSED_HOLIDAY"
            is_open = False
            note = f"Mandi closed for {apmc_closure}"
            farmer_alerts.append(
                f"{d_str} ({weekday}): {mandi_name} is CLOSED for {apmc_closure}. Plan transport for another day."
            )
        elif govt_holiday:
            status = "GOVT_HOLIDAY_LIKELY_OPEN"
            is_open = True
            note = f"Karnataka Govt Holiday ({govt_holiday}) - APMC usually open"
            farmer_alerts.append(
                f"{d_str} ({weekday}): Govt Public Holiday ({govt_holiday}). Most APMCs remain open, but confirm local timings before travelling."
            )
        else:
            status = "OPEN"
            is_open = True
            note = "Regular trading day"

        calendar_window.append({
            "date": d_str,
            "weekday": weekday,
            "is_open": is_open,
            "status": status,
            "govt_holiday": govt_holiday or "None",
            "note": note,
        })

    # Also compute the next 7 actual open selling dates (skipping closed days)
    next_7_open_dates = []
    cursor = start + timedelta(days=1)
    while len(next_7_open_dates) < 7:
        if is_mandi_operating_day(district, mandi_name, cursor):
            next_7_open_dates.append(cursor.strftime("%Y-%m-%d"))
        cursor += timedelta(days=1)

    return {
        "district": district,
        "mandi_name": mandi_name,
        "next_7_calendar_days": calendar_window,
        "next_7_open_selling_dates": next_7_open_dates,
        "farmer_holiday_alerts": farmer_alerts,
    }


if __name__ == "__main__":
    # Test around Christmas (2026-12-25) to see automatic Govt Holiday notification
    res = get_next_7_days_calendar("Bengaluru", "Yeshwanthpur APMC", "2026-12-20")
    print("Next 7 open selling dates:", res["next_7_open_selling_dates"])
    print("Farmer alerts:", res["farmer_holiday_alerts"])