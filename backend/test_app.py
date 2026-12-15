import json
import os
import subprocess
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from . import explain, graph, history
from .main import app, gate

client = TestClient(app, headers={"X-Session": "a" * 64})


def submit(**body):
    return client.post("/api/recommendation", json=body)


class Application(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.env = patch.dict(
            os.environ,
            dict(GEMINI_API_KEY="", ENABLE_PERSISTENCE="false", DATA_GOV_API_KEY=""),
        )
        cls.env.start()
        cls.data = graph.engine({"mode": "wait"})
        cls.valid = dict(cls.data["inputs"], mode="real", harvest_date="2026-12-01")

    @classmethod
    def tearDownClass(cls):
        cls.env.stop()

    def test_catalog(self):
        self.assertEqual(client.get("/health").status_code, 200)
        self.assertIn("Ramanagara", client.get("/api/catalog").json()["districts"])
        with patch.object(graph, "catalog", side_effect=FileNotFoundError):
            self.assertEqual(submit(**self.valid).status_code, 503)

    def test_validation(self):
        for k, v in dict(
            quantity_quintals=-2,
            farmer_coordinates=[91, 1],
            existing_spoilage_rate=2,
            daily_spoilage_rate=-1,
            max_storage_days=8,
            other_costs=-10,
            crop="missing",
            farmer_district="wrong",
            harvest_date="bad",
            farmer_location=" ",
        ).items():
            self.assertEqual(submit(**{**self.valid, k: v}).status_code, 422, k)
        self.assertEqual(
            graph.workflow.invoke(dict(request={}))["steps"], ["validate", "finish"]
        )
        with gate:
            self.assertEqual(submit(**self.valid).status_code, 409)

    def test_preserve(self):
        for status in [
            "SUCCESS",
            "NO_ELIGIBLE_SELLING_OPTIONS",
            "NO_PROFITABLE_SELLING_OPTIONS",
        ]:
            data = json.loads(json.dumps(self.data))
            r = data["analytical_result"]
            r["status"] = status
            if status != "SUCCESS":
                r["best_selling_option"] = None
            original = json.dumps(r)
            with patch.object(graph, "engine", return_value=data) as run:
                res = submit(**self.valid).json()
                run.assert_called_once_with(self.valid)
                self.assertEqual(res["analytical_result"], json.loads(original))
                self.assertEqual(res["summary"]["source"], "Template")
                self.assertFalse(res["summary"]["reliability"]["live_key"])
                self.assertEqual(res["persistence"], "disabled")
                self.assertIn(
                    "recommendation" if status == "SUCCESS" else "no_recommendation",
                    res["steps"],
                )

    def test_once_in_worker(self):
        from profit_optimisation import integration

        from .worker import real

        with patch.object(integration, "run_profit_optimisation", return_value={}) as f:
            real({"crop": "Beans"})
            f.assert_called_once_with(crop="Beans")

    def test_demo(self):
        for mode, decision in [
            ("now", "SELL_NOW"),
            ("wait", "WAIT_AND_SELL"),
            ("empty", "INSUFFICIENT_DATA_OR_ELIGIBILITY"),
            ("expand", "SELL_NOW"),
            ("risk", "WAIT_AND_SELL"),
        ]:
            res = submit(mode=mode).json()
            r = res["analytical_result"]
            self.assertEqual(r["decision"], decision)
            if mode == "wait":
                self.assertEqual(r["benefit_of_waiting"], 70136.4)
            if mode == "risk":
                self.assertTrue(r["best_lower_risk_option"])
            if mode == "expand":
                self.assertTrue(r["search_expanded"])
            if mode == "empty":
                self.assertFalse(res["summary"]["reliability"]["actionable"])

    def test_failures(self):
        for error, code in [
            (RuntimeError(), 503),
            (subprocess.TimeoutExpired("x", 1), 504),
        ]:
            with patch.object(graph, "engine", side_effect=error):
                self.assertEqual(submit(**self.valid).status_code, code)

    @patch.dict(
        os.environ,
        GEMINI_API_KEY="test",
        GEMINI_MODEL="test",
        ENABLE_PERSISTENCE="true",
        SUPABASE_URL="https://example.invalid",
        SUPABASE_SERVICE_ROLE_KEY="test",
    )
    def test_remote(self):
        with (
            patch.object(graph, "engine", return_value=self.data),
            patch.object(history, "db", side_effect=ConnectionError),
        ):
            for error in [RuntimeError("429"), TimeoutError(), None]:
                with patch.object(
                    explain,
                    "generate",
                    side_effect=error,
                    return_value=["sell elsewhere"],
                ):
                    res = submit(**self.valid).json()
                    self.assertEqual(res["persistence"], "failed")
                    self.assertEqual(
                        res["steps"][-5:],
                        ["gemini", "fallback", "persist", "session_only", "finish"],
                    )
                    self.assertEqual(
                        res["analytical_result"], self.data["analytical_result"]
                    )
            with (
                patch.object(
                    explain,
                    "generate",
                    return_value={"focus":["waiting"]},
                ),
                patch.object(history, "db") as db,
            ):
                res = submit(**self.valid).json()
                self.assertEqual(res["persistence"], "saved")
                self.assertNotIn("fallback", res["steps"])
                self.assertTrue(res["summary"]["advisory"]["kn"]["lines"])
                self.assertNotIn("question", res["summary"]["advisory"]["kn"])
                self.assertNotIn("advisory", db.call_args.args[1])
                for payload in [db.call_args.args[1], explain.context(self.data)]:
                    for sensitive in [
                        "12.716906",
                        "farmer_location",
                        "coordinates",
                        "77.27503",
                    ]:
                        self.assertNotIn(sensitive, json.dumps(payload))

    def test_session(self):
        self.assertEqual(TestClient(app).get("/api/history").status_code, 422)
        with patch.dict(os.environ, ENABLE_PERSISTENCE="true", SUPABASE_URL=""):
            self.assertFalse(history.enabled())
        with (
            patch.dict(
                os.environ,
                ENABLE_PERSISTENCE="true",
                SUPABASE_URL="https://example.invalid",
                SUPABASE_SERVICE_ROLE_KEY="x",
            ),
            patch("httpx.Client.get") as get,
        ):
            get.return_value.raise_for_status.return_value.json.return_value = []
            for t in ["a", "b"]:
                client.get("/api/history", headers={"X-Session": t * 64})
                self.assertEqual(
                    get.call_args.kwargs["params"]["owner_hash"],
                    "eq." + history.owner(t * 64),
                )


if __name__ == "__main__":
    unittest.main()
