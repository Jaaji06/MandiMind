"""One disposable interpreter per analysis. No shared demo patches or output files."""

import contextlib
import json
import math
import os
import sys
import tempfile
from datetime import date
from pathlib import Path
from unittest.mock import patch


def demo(mode):
    from profit_optimisation.risk_integration import attach_risk_assessments
    from profit_optimisation.test_recommendation_engine import MANDIS
    from profit_optimisation.test_search_orchestrator import (
        PARAMETERS,
        create_mandis,
        run_test_search,
    )

    rows = create_mandis()
    if mode in ("expand", "empty"):
        rows[0]["data_source"] = "HISTORICAL_FALLBACK"
    if mode == "empty":
        rows[1]["data_source"] = "HISTORICAL_FALLBACK"
    if mode == "risk":
        rows = [m.copy() for m in MANDIS]
    forecasts = {}

    def future(crop, mandi_name, steps):
        prices = [3900, 4500, 4100] if mode in ("wait", "risk") else [3100, 3200, 3300]
        if mode in ("empty", "expand"):
            prices = []
        forecasts[mandi_name] = dict(
            is_actionable=bool(prices),
            selected_model="TEST_MODEL",
            calendar_status="PROVISIONAL",
            data_status="RECENT" if prices else "STALE",
            forecast=[
                dict(estimated_date=f"2026-12-{15 + i}", predicted_modal_price=p)
                for i, p in enumerate(prices)
            ],
        )
        return dict(
            status="SUCCESS" if prices else "NON_ACTIONABLE",
            selected_model="TEST_MODEL",
            calendar_status="PROVISIONAL",
            data_status=forecasts[mandi_name]["data_status"],
            warning="Simulated forecast",
            forecast=[
                dict(
                    selling_date=p["estimated_date"],
                    predicted_price=p["predicted_modal_price"],
                    storage_days=i + 1,
                    date_is_estimated=True,
                )
                for i, p in enumerate(forecasts[mandi_name]["forecast"])
            ],
        )

    result, calls = run_test_search(rows, forecast_fetcher=future)

    def risk(crop, name):
        level = "HIGH" if name == rows[0]["mandi_name"] else "LOW"
        return dict(
            status="SUCCESS",
            price_risk=level,
            data_risk="LOW",
            forecast_risk="GOOD",
            overall_risk=level,
            trend="STABLE",
            warning_flags=["Simulated risk"],
        )

    result = attach_risk_assessments(PARAMETERS["crop"], result, risk)
    for i, m in enumerate(rows):
        if m["mandi_name"] in calls:
            m["road_distance_km"] = 1.3 if i == 0 else 25
        m["history"] = [
            [f"2026-12-{10 + j}", m["current_modal_price"] + v]
            for j, v in enumerate([-120, -80, -110, -30, 0])
        ]
    return result, rows, forecasts, PARAMETERS


def real(params):
    import pandas as pd

    from profit_optimisation import forecast_integration as fi
    from profit_optimisation import search_orchestrator as search
    from profit_optimisation.integration import run_profit_optimisation
    from profit_optimisation.market_data_adapter import MASTER_CSV, prepare_price_dates, validated_csv

    risk_metrics = {}
    risk = fi.get_risk_assessment
    markets = []
    forecasts = {}
    candidates, group, forecast = (
        search.get_all_crop_mandis,
        search.evaluate_search_group,
        fi.get_forecast,
    )

    def observe(*a, **kw):
        values = candidates(*a, **kw)
        markets.extend(m.copy() for m in values)
        return values

    def capture(*a, **kw):
        value = forecast(*a, **kw)
        forecasts[kw["market"]] = value
        return value

    def capture_risk(*a, **kw):
        result = risk(*a, **kw)
        risk_metrics[kw["market"]] = dict(
            volatility=result.get("volatility", {}).get("volatility_level"),
            reliability=result.get("forecast_reliability", {}).get("reliability_level"),
        )
        return result

    def routes(*a, **kw):
        value = group(*a, **kw)
        for m in value["routed_mandis"]:
            for item in markets:
                if search.get_mandi_key(item) == search.get_mandi_key(m):
                    item.update(m)
        for v in value["forecasts_by_mandi"].values():
            forecasts.setdefault(
                v["mandi_name"],
                dict(status=v["status"], is_actionable=False, forecast=[]),
            )
        return value

    with (
        patch.object(search, "get_all_crop_mandis", observe),
        patch.object(search, "evaluate_search_group", routes),
        patch.object(fi, "get_forecast", capture),
        patch.object(fi, "get_risk_assessment", capture_risk),
    ):
        result = run_profit_optimisation(**params)
    df = prepare_price_dates(validated_csv(pd.read_csv(MASTER_CSV)))
    df = df[df.Commodity.str.strip().str.casefold() == params["crop"].casefold()]
    for m in markets:
        m["risk_metrics"] = risk_metrics.get(m["mandi_name"], {})
        data = df[(df.District == m["district"]) & (df.Market == m["mandi_name"])].tail(
            90
        )
        m["history"] = [
            [r._parsed_date.date().isoformat(), float(r.Modal_Price)]
            for _, r in data.iterrows()
            if math.isfinite(r.Modal_Price)
        ]
    return result, markets, forecasts, params


def run(request, tmp):
    from agents.price_forecasting import predict_multi_series, risk_assessment_agent

    predict_multi_series.RESULT_DIR = risk_assessment_agent.RISK_OUTPUT_DIR = Path(tmp)
    import csv

    from profit_optimisation.cost_calculator import calculate_total_costs
    from profit_optimisation.profit_calculator import calculate_net_profit
    from profit_optimisation.road_distance import get_verified_mandi_coordinates

    mode = request.pop("mode")
    harvest = request.pop("harvest_date", None)
    result, markets, forecasts, p = real(request) if mode == "real" else demo(mode)
    costs = {
        k: p[k]
        for k in [
            "quantity_quintals",
            "fixed_transport_charge",
            "transport_cost_per_km",
            "storage_cost_per_quintal_per_day",
            "handling_cost_per_quintal",
            "other_costs",
        ]
    }
    if mode == "real":
        try:
            with open(
                "agents/price_forecasting/results/multi_series/multi_series_model_summary.csv",
                encoding="utf-8-sig",
            ) as f:
                metrics = {
                    (
                        r["Commodity"].casefold(),
                        predict_multi_series.normalize_market(r["Market"]),
                    ): r
                    for r in csv.DictReader(f)
                }
            for name, fc in forecasts.items():
                row = metrics.get(
                    (p["crop"].casefold(), predict_multi_series.normalize_market(name))
                )
                if row and fc.get("selected_model") == row["Selected_Model"]:
                    for key in ("MAE", "RMSE"):
                        val = float(row["Holdout_" + row["Selected_Model"] + "_" + key])
                        if math.isfinite(val):
                            fc[key.lower()] = val
        except (OSError, KeyError, ValueError):
            pass
    breakdown = {}
    for o in result["ranked_selling_options"]:
        parts = calculate_total_costs(
            distance_km=o["road_distance_km"], storage_days=o["storage_days"], **costs
        )
        if math.isclose(parts["total_cost"], o["total_expenses"], abs_tol=0.001):
            breakdown[o["mandi_name"] + o["selling_date"]] = parts
    try:
        with open(
            "market_intelligence/data/mandi_operating_days.csv", encoding="utf-8-sig"
        ) as f:
            calendar = {
                (r["district"], r["mandi_name"]): r["trade_days"]
                + " · "
                + r["verification_status"]
                for r in csv.DictReader(f)
            }
    except (OSError, KeyError):
        calendar = {}
    for m in markets:
        name, district = m["mandi_name"], m["district"]
        try:
            m["pin"] = get_verified_mandi_coordinates(name, district)
        except (OSError, ValueError, KeyError):
            m["pin"] = None
        m["schedule"] = calendar.get((district, name))
        d = m.get("road_distance_km")
        if m["history"]:
            day, price = m["history"][-1]
            m["age"] = (
                date.fromisoformat(str(result["reference_date"]))
                - date.fromisoformat(day)
            ).days
            if (
                mode == "real"
                and m["pin"]
                and d is not None
                and 0 <= d <= p["max_distance_km"]
                and price > 0
                and m["age"] >= 0
            ):
                total = calculate_total_costs(distance_km=d, storage_days=0, **costs)
                m["indicative"] = calculate_net_profit(
                    p["quantity_quintals"], price, p["existing_spoilage_rate"], total
                )["net_profit"]
    return dict(
        analytical_result=result,
        markets=markets,
        forecasts=forecasts,
        breakdown=breakdown,
        inputs=dict(p, harvest_date=harvest),
    )


if __name__ == "__main__":
    with (
        tempfile.TemporaryDirectory() as tmp,
        open(os.devnull, "w") as sink,
        contextlib.redirect_stdout(sink),
    ):
        data = run(json.load(sys.stdin), tmp)
    print(
        json.dumps(
            data,
            default=lambda o: o.item() if hasattr(o, "item") else str(o),
            allow_nan=False,
        )
    )
