"""Check that adding intervals cannot change forecast price or eligibility."""
import sys
from pathlib import Path
from functools import lru_cache
from unittest.mock import patch
from contextlib import redirect_stdout
import os
import tempfile
import pandas as pd
root = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root))
from agents.price_forecasting import predict_multi_series as p, intervals
from agents.price_forecasting.forecasting_agent import get_forecast
from agents.price_forecasting.forecast_calendar_adapter import active_series

rows = []
with tempfile.TemporaryDirectory() as tmp, patch.object(p,'RESULT_DIR',Path(tmp)), patch.object(
        p,'load_historical_data',lru_cache(1)(p.load_historical_data)), open(os.devnull,'w') as sink,redirect_stdout(sink):
    for series in active_series():
        args = series['Commodity'],series['Market']
        with patch.object(intervals,'attach',return_value=None):
            before = get_forecast(*args)
        after = get_forecast(*args)
        count = 0
        for point in after['forecast']:
            band = point.pop('interval',None)
            if band:
                count += 1
                assert after['is_actionable']
                assert band['lower'] <= point['predicted_modal_price'] <= band['upper']
                assert band['model_step']==after['forecast_bridged_sessions']+point['forecast_step']
        assert before==after and len(after['forecast'])==7
        rows.append([*args,after['is_actionable'],count])
df = pd.DataFrame(rows,columns=['crop','market','actionable','intervals'])
df.to_csv(Path(__file__).with_name('availability.csv'),index=False)
print(df.groupby(['actionable','intervals']).size())
