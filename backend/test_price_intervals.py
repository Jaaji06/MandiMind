from unittest import TestCase
from unittest.mock import patch
from agents.price_forecasting import intervals


class IntervalTests(TestCase):
    def result(self):
        return dict(commodity='Maize', selected_model='Naive',latest_historical_date='2026-12-12',
                    is_actionable=True,data_status='RECENT',forecast_bridged_sessions=2,
                    forecast=[dict(forecast_step=1,predicted_modal_price=3147.)])

    def test_bridge(self):
        result = self.result()
        intervals.attach(result,'Ranebennur APMC')
        b = result['forecast'][0]['interval']
        self.assertEqual((b['model_step'],b['lower'],b['upper'],b['tested']),(3,2818,3476,34))

    def test_unavailable(self):
        for change in [dict(is_actionable=False),dict(data_status='STALE'),
                       dict(selected_model='XGBoost'),dict(latest_historical_date='2027-02-01')]:
            result = {**self.result(),**change}
            intervals.attach(result,'Ranebennur')
            self.assertNotIn('interval',result['forecast'][0])

    def test_missing_table(self):
        result = self.result()
        with patch.object(intervals,'load',side_effect=OSError):
            intervals.attach(result,'Ranebennur')
        self.assertEqual(result,self.result())

    def test_small_sample(self):
        result = self.result()
        with patch.object(intervals,'load',return_value={('maize','ranebennur','Naive',3):
                dict(calibration=29,tested=12,hits=10,radius=42,through='2026-12-12')}):
            intervals.attach(result,'Ranebennur')
        self.assertEqual(result,self.result())
