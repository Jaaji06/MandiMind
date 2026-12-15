"""Controlled external inputs, real analytical modules. Never write model results in place."""

import contextlib
import io
import tempfile
from datetime import date
from unittest import TestCase
from unittest.mock import patch
from pathlib import Path
import pandas as pd


class Integration(TestCase):
    def test_four_agents(self):
        from profit_optimisation import search_orchestrator as search
        from profit_optimisation import forecast_integration as fi
        from profit_optimisation import market_data_adapter as adapter
        from profit_optimisation.test_search_orchestrator import PARAMETERS
        from agents.price_forecasting import (
            predict_multi_series as predict,
            risk_assessment_agent as risk,
        )
        from .worker import run
        from .graph import Farmer

        request = Farmer(**PARAMETERS).model_dump(mode="json")
        name = "Ramanagara APMC"
        def master(tmp):
            df = pd.read_csv(adapter.MASTER_CSV)
            path = Path(tmp) / "master.csv"
            df.loc[len(df)] = ["Tomato","Bengaluru",name,"14/12/2026",3000,3900,3600]
            df.to_csv(path, index=False)
            return path

        route = pd.DataFrame(
            [
                dict(
                    mandi_name=name,
                    district="Bengaluru",
                    road_distance_km=1.3,
                    status="SUCCESS",
                )
            ]
        )
        with (
            tempfile.TemporaryDirectory() as tmp,
            contextlib.redirect_stdout(io.StringIO()),
            patch.object(predict, "RESULT_DIR", Path(tmp)),
            patch.object(risk, "RISK_OUTPUT_DIR", Path(tmp)),
            patch.object(search, "date") as clock,
            patch.object(adapter, "MASTER_CSV", master(tmp)),
            patch("market_intelligence.src.live_prices.today", return_value="2026-12-14"),
            patch("requests.sessions.Session.request", side_effect=AssertionError("unexpected network")) as feed,
            patch.object(
                search, "calculate_distances_for_mandis", return_value=route
            ) as routes,
            patch.object(fi, "get_forecast", wraps=fi.get_forecast) as forecast,
            patch.object(
                fi, "get_risk_assessment", wraps=fi.get_risk_assessment
            ) as assess,
        ):
            clock.today.return_value = date(2026, 12, 14)
            d = run(request, tmp)
            feed.assert_not_called()
            self.assertTrue(any(m["data_source"]=="DAILY_CSV" for m in d["markets"]))
            self.assertEqual(
                routes.call_args.kwargs["farmer_coordinates"],
                list(PARAMETERS["farmer_coordinates"]),
            )
            self.assertTrue(forecast.called)
            self.assertTrue(assess.called)
            b = d["analytical_result"]["best_selling_option"]
            self.assertEqual(b["mandi_name"], name)
            self.assertEqual(b["risk_assessment"]["status"], "SUCCESS")
            self.assertTrue(d["forecasts"][name]["forecast"])
            self.assertAlmostEqual(
                d["breakdown"][name + b["selling_date"]]["total_cost"],
                b["total_expenses"],
            )
