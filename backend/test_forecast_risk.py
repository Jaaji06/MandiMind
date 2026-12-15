from unittest import TestCase

from agents.price_forecasting.forecast_calendar_adapter import active_market, active_series
from agents.price_forecasting.risk_assessment_agent import compare_model, get_risk_level, weighted_candidate
from agents.price_forecasting.predict_multi_series import find_series_metadata


class ForecastRiskTests(TestCase):
    def test_aliases(self):
        for crop, old, new in [("Beans", "Bangarpet APMC", "Bangarapet"),
                               ("Onion", "Hubli (Amaragol)", "Amaragol"),
                               ("Cotton", "Nargunda", "Nargund")]:
            self.assertEqual(active_market(crop, old), new)

    def test_catalog_models(self):
        ids = set()
        for row in active_series():
            key = row["Commodity"], active_market(row["Commodity"], row["Market"])
            self.assertNotIn(key, ids)
            ids.add(key)
            self.assertEqual(find_series_metadata(*key)[0]["selected_model"], row["Selected_Model"])

    def test_selected_model_can_underperform(self):
        self.assertEqual(compare_model("XGBoost", 110, 100), ("POOR", -10))
        self.assertEqual(compare_model("XGBoost", 1, 0)[0], "POOR")
        self.assertEqual(compare_model("Naive", 120, 120)[0], "BASELINE_ONLY")

    def test_boundaries(self):
        self.assertEqual(compare_model("XGBoost", 95, 100)[0], "GOOD")
        self.assertEqual(compare_model("XGBoost", 105, 100)[0], "MODERATE")
        self.assertEqual(get_risk_level("MEDIUM", "LOW", "GOOD"), "MEDIUM")
        self.assertEqual(get_risk_level("LOW", "LOW", "UNKNOWN"), "UNKNOWN")
        self.assertEqual(get_risk_level("LOW", "LOW", "POOR"), "HIGH")

    def test_weighted_extreme(self):
        v = {"coefficient_of_variation": .6, "p90_daily_absolute_log_return": .05}
        self.assertEqual(weighted_candidate("HIGH", "LOW", "GOOD", v), "HIGH")
