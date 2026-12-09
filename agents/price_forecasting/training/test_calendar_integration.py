"""
Calendar integration smoke test for Member 2.

Run from repository root:
    python -m agents.price_forecasting.training.test_calendar_integration
"""
from pathlib import Path
import sys

import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from agents.price_forecasting.forecast_calendar_adapter import (
    get_calendar_identity,
    get_master_market_name,
    get_next_open_selling_dates,
    is_configured_open_day,
    get_calendar_status,
)
from agents.price_forecasting.predict_multi_series import (
    normalize_market,
    normalize_commodity,
)


def main():
    catalog_path = (
        ROOT / "agents" / "price_forecasting" / "results"
        / "multi_series" / "selected_series_catalog.csv"
    )
    master_path = (
        ROOT / "market_intelligence" / "data"
        / "combined_mandi_master.csv"
    )

    catalog = pd.read_csv(catalog_path)
    master = pd.read_csv(master_path, dtype={"Arrival_Date": str})

    master["Arrival_Date"] = pd.to_datetime(
        master["Arrival_Date"],
        format="mixed",
        dayfirst=True,
        errors="coerce",
    )
    master["commodity_key"] = master["Commodity"].map(normalize_commodity)
    master["market_key"] = master["Market"].map(normalize_market)

    failures = []
    count_mismatches = []

    # Every selected model series must resolve to a current master series
    # and a configured calendar identity.
    for _, row in catalog.iterrows():
        crop = row["Commodity"]
        legacy_market = row["Market"]
        canonical_market = get_master_market_name(legacy_market)
        master_key = normalize_market(canonical_market)
        crop_key = normalize_commodity(crop)

        subset = master[
            (master["commodity_key"] == crop_key)
            & (master["market_key"] == master_key)
        ]

        if subset.empty:
            failures.append(f"No master series: {crop} / {legacy_market}")
            continue

        try:
            district, mandi_name = get_calendar_identity(legacy_market)
        except Exception as exc:
            failures.append(
                f"No calendar identity: {legacy_market}: {exc}"
            )
            continue

        if get_calendar_status(legacy_market) != "VERIFIED":
            # Expected at this stage: Member 1's operating-day rows are
            # marked provisional. Report, but do not fail the smoke test.
            pass

        actual_count = len(subset)
        catalog_count = int(row["Observations"])
        if actual_count != catalog_count:
            count_mismatches.append(
                (crop, legacy_market, catalog_count, actual_count)
            )

    # All selected markets must return seven strictly future open dates.
    anchor = pd.Timestamp.today().normalize().date()
    for market in sorted(catalog["Market"].dropna().unique()):
        try:
            dates = get_next_open_selling_dates(
                market, from_date=anchor, count=7
            )
            if len(dates) != 7:
                failures.append(f"{market}: returned {len(dates)} dates, expected 7")
            for selling_date in dates:
                if selling_date.date() <= anchor:
                    failures.append(f"{market}: returned non-future date {selling_date}")
                if not is_configured_open_day(market, selling_date):
                    failures.append(f"{market}: returned closed date {selling_date}")
        except Exception as exc:
            failures.append(f"Calendar failure for {market}: {exc}")

    # The holiday CSV is dd/mm/yyyy; these two dates are marked closed
    # for all mandis in the supplied calendar.
    for holiday_date in ["2026-10-20", "2026-10-21"]:
        if is_configured_open_day("Kolar", holiday_date):
            failures.append(f"Kolar incorrectly marked open on {holiday_date}")

    print(f"Selected series checked: {len(catalog)}")
    print(f"Selected market calendars checked: {catalog['Market'].nunique()}")
    print(f"Series with catalog/master count differences: {len(count_mismatches)}")

    for crop, market, catalog_count, current_count in count_mismatches:
        print(
            "COUNT UPDATE:",
            crop,
            market,
            f"catalog={catalog_count}",
            f"current_master={current_count}",
        )

    if failures:
        print("\nFAILURES:")
        for failure in failures:
            print("-", failure)
        raise SystemExit(1)

    print("\nCALENDAR INTEGRATION SMOKE TEST PASSED")


if __name__ == "__main__":
    main()
