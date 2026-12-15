"""Generate owner review queues without editing price or calendar records."""
import csv
import json
from agents.price_forecasting import risk_assessment_agent as r
from agents.price_forecasting.forecast_calendar_adapter import get_master_market_name


def write(name, rows):
    with (r.RESULTS_DIR/name).open("w", encoding="utf-8-sig", newline="") as output:
        writer = csv.DictWriter(output, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def review():
    rows = []
    with (r.RESULTS_DIR/"multi_series/forecasting_interface_test.csv").open(encoding="utf-8-sig") as file:
        for line in csv.DictReader(file):
            crop, market = line["Commodity"], line["Market"]
            key = r.safe_filename(r.normalise_name(get_master_market_name(market)))
            path = r.RISK_OUTPUT_DIR / (r.safe_filename(r.normalise_name(crop))+"__"+key+"__risk.json")
            risk = json.loads(path.read_text(encoding="utf-8"))
            quality = risk["data_reliability"]
            model = risk["forecast_reliability"]
            if model.get("evaluated_model") != line["Actual_Model"] or line["Status"] != "PASS":
                raise ValueError(f"Check model for {crop}, {market}")
            rows.append(dict(Crop=crop, Market=market, Actionable=line["Is_Actionable"],
                Last_observation=quality["latest_observation_date"], Days_old=quality["data_staleness_days"],
                Missed_sessions=quality["expected_trade_sessions_since_latest"],
                Model=model["evaluated_model"], Reliability=risk["forecast_risk"],
                Price=risk["price_risk"], Data=risk["data_risk"], Overall=risk["overall_risk"],
                Extreme_changes=quality["price_changes_over_100_percent"],
                Warnings=" | ".join(risk["warning_flags"])))
    write("series_review.csv", rows)
    calendar = []
    with (r.MASTER_DATA.parent/"mandi_operating_days.csv").open(encoding="utf-8-sig") as file:
        for line in csv.DictReader(file):
            enabled = [d for d in "mon tue wed thu fri sat sun".split() if line[d].lower()=="yes"]
            listed = sorted({d.strip().lower()[:3] for d in line["trade_days"].split(",") if d.strip()})
            missing = line["trade_days"].strip().lower() in ("", "not available", "nan", "none")
            if line["trade_days"].strip().lower() == "daily":
                listed = sorted("mon tue wed thu fri sat sun".split())
            calendar.append(dict(District=line["district"], Market=line["mandi_name"],
                Status=line["verification_status"], Enabled=" ".join(enabled), Listed=line["trade_days"],
                Missing_listing=missing, Count_mismatch=None if missing else len(enabled)!=len(listed),
                Weekday_mismatch=None if missing else sorted(enabled)!=listed))
    write("calendar_review.csv", calendar)
    print(len(rows), "series,", len(calendar), "schedules,", sum(bool(x["Count_mismatch"]) for x in calendar),
          "count differences,", sum(bool(x["Weekday_mismatch"]) for x in calendar), "weekday differences")


if __name__ == "__main__":
    review()
