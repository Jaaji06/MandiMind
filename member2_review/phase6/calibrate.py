"""Historical seven-session price intervals. Run from the MandiMind root."""
import os
import sys
import math
from pathlib import Path
import numpy as np
import pandas as pd
from xgboost import XGBRegressor

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0,str(ROOT))
from agents.price_forecasting.forecast_calendar_adapter import get_master_market_name, get_next_open_selling_dates
from agents.price_forecasting.training.train_multi_series import XGB_PARAMS
from agents.price_forecasting.predict_multi_series import FEATURES, build_features
from market_intelligence.src.live_prices import validated_csv

RESULTS = ROOT/'agents/price_forecasting/results/multi_series'


def features(y, dates):
    x = {f'lag_{k}':y[:,-k] for k in [1,2,3,7,14]}
    for k in [7,14]:
        x[f'rolling_mean_{k}'] = y[:,-k:].mean(axis=1)
        x[f'rolling_std_{k}'] = y[:,-k:].std(axis=1,ddof=1)
    for k in [1,7]:
        prev = y[:,-k-1]
        x[f'pct_change_{k}'] = (y[:,-1]-prev)/np.maximum(abs(prev),1e-8)*100
    x['month'] = dates.month
    x['day_of_week'] = dates.dayofweek
    return pd.DataFrame(x)[FEATURES]


def simulate(row, data):
    p = data.groupby('Arrival_Date').Modal_Price.median().sort_index()
    p.index = pd.to_datetime(p.index)
    y = p.to_numpy(dtype=float)
    n = len(y)
    first = max(int(row.Development_Observations), n-210)
    if first>=n:
        raise ValueError('Master history incomplete')
    boundary = p.index[first+int(.70*(n-first))]
    # Each origin is the latest observed price. Include two possible bridge steps.
    dates = [get_next_open_selling_dates(row.Market,d,9) for d in p.index[first-1:-1]]
    dates = np.array(dates,dtype='datetime64[ns]')
    pred = np.repeat(y[first-1:-1,None],9,axis=1)
    if row.Selected_Model=='XGBoost':
        windows = np.lib.stride_tricks.sliding_window_view(y,14)
        x = features(windows[:-1],p.index[14:])
        np.testing.assert_allclose(x.iloc[0].values, build_features(y[:14],p.index[14]).values[0])
        for i in range(first,n,30):
            params = dict(XGB_PARAMS,n_jobs=1)
            model = XGBRegressor(**params).fit(x.iloc[:i-14],y[14:i])
            stop = min(i+30,n)
            sl = slice(i-first,stop-first)
            hist = windows[i-14:stop-14]
            for h in range(9):
                step = features(hist,pd.DatetimeIndex(dates[sl,h]))
                val = np.maximum(0,model.predict(step))
                pred[sl,h] = val
                hist = np.column_stack([hist[:,1:],val])
    else:
        assert row.Selected_Model=='Naive'
    assert np.isfinite(pred).all()
    records = []
    for h in range(9):
        q = pd.DataFrame(dict(origin=p.index[first-1:-1],target=dates[:,h],prediction=pred[:,h]))
        q['actual'] = q.target.map(p)
        q = q.dropna().drop_duplicates('target',keep='last')
        errors = (q.actual-q.prediction).abs()
        cal = errors[q.target<boundary]
        test = errors[q.origin>=boundary]
        width = coverage = hits = None
        if len(cal)>=30 and len(test)>=10:
            width = math.ceil(sorted(cal)[math.ceil(.90*(len(cal)+1))-1]*100)/100
            hits = int((test<=width).sum())
            coverage = round(100*hits/len(test),2)
        records.append(dict(crop=row.Commodity,market=row.Market,model=row.Selected_Model,
            step=h+1,through=p.index[-1].date(),split=boundary.date(),calibration=len(cal),
            tested=len(test),radius=width,hits=hits,coverage=coverage))
    return records


def main():
    master = validated_csv(pd.read_csv(ROOT/'market_intelligence/data/combined_mandi_master.csv'))
    master['Market'] = master.Market.str.replace(r' APMC$','',regex=True)
    groups = master.groupby(['Commodity','Market'])
    catalog = pd.read_csv(RESULTS/'multi_series_model_summary.csv')
    output = []
    for row in catalog.itertuples():
        data = groups.get_group((row.Commodity,get_master_market_name(row.Market).removesuffix(' APMC')))
        output.extend(simulate(row,data))
        print(row.Index+1,row.Market,flush=True)
    target = RESULTS/'price_intervals.csv'
    temp = target.with_suffix('.tmp')
    pd.DataFrame(output).to_csv(temp,index=False)
    os.replace(temp,target)


if __name__=='__main__':
    main()
