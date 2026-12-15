"""Offline expanding-window experiment. Never replaces deployed models."""
from pathlib import Path
import sys
import pandas as pd
import numpy as np
from xgboost import XGBRegressor

out = Path(__file__).resolve().parent
root = out.parents[1]
sys.path.insert(0,str(root))
from agents.price_forecasting.predict_multi_series import build_features, FEATURES
from agents.price_forecasting.forecast_calendar_adapter import get_master_market_name, get_next_open_selling_dates


def design(d, expanded):
    p = d.Modal_Price.shift()
    x = pd.DataFrame(index=d.index)
    for lag in (1,2,3,7,14):
        x[f'lag_{lag}'] = p.shift(lag-1)
    for w in (7,14):
        x[f'rolling_mean_{w}'] = p.rolling(w).mean()
        x[f'rolling_std_{w}'] = p.rolling(w).std()
    for w in (1,7):
        x[f'pct_change_{w}'] = p.pct_change(w,fill_method=None)*100
    x['month'] = d.day.dt.month
    x['day_of_week'] = d.day.dt.dayofweek
    x = x[FEATURES].copy()
    if expanded:
        x['lag30'] = p.shift(29)
        x['mean30'] = p.rolling(30).mean()
        x['std30'] = p.rolling(30).std()
        x['ema'] = p.ewm(span=10,adjust=False).mean()
        x['momentum'] = p - p.shift(14)
        x['spread'] = (d.Max_Price-d.Min_Price).shift().ffill()
        x['gap'] = d.day.diff().dt.days
        angle = d.day.dt.dayofyear * 2*np.pi/365.25
        x['sin'] = np.sin(angle)
        x['cos'] = np.cos(angle)
    return x


def run():
    master = pd.read_csv(root/'market_intelligence/data/combined_mandi_master.csv')
    master['day'] = pd.to_datetime(master.Arrival_Date,format='%d/%m/%Y')
    review = pd.read_csv(root/'agents/price_forecasting/results/series_review.csv')
    rows = []
    for r in review[review.Reliability=='POOR'].itertuples():
        name = get_master_market_name(r.Market).removesuffix(' APMC')+' APMC'
        d = master[(master.Commodity==r.Crop)&(master.Market==name)&(master.Modal_Price>0)].sort_values('day').reset_index(drop=True)
        assert len(d)>=300 and d.day.is_unique, name
        y = d.Modal_Price.to_numpy()
        designs = [design(d,e) for e in [False,True]]
        for i in range(len(d)-56,len(d),7):
            dates = get_next_open_selling_dates(r.Market,d.day.iloc[i-1],7)
            pred = {'Naive':[y[i-1]]*7}
            for e,label in enumerate(['Original','Expanded']):
                model = XGBRegressor(n_estimators=300,max_depth=2,learning_rate=.05,
                    subsample=.8,colsample_bytree=.8,random_state=42,n_jobs=1)
                start = 30 if e else 14
                model.fit(designs[e].iloc[start:i],y[start:i])
                history = d.iloc[:i].copy()
                pred[label] = []
                for dt in dates:
                    history.loc[len(history),'day'] = dt
                    x = design(history,e).tail(1)
                    if not e:
                        np.testing.assert_allclose(x,build_features(history.Modal_Price.iloc[:-1],dt),atol=1e-5)
                    value = float(model.predict(x)[0])
                    assert np.isfinite(value)
                    history.loc[len(history)-1,'Modal_Price'] = value
                    pred[label].append(value)
            for j,dt in enumerate(dates):
                rows.append(dict(Crop=r.Crop,Market=r.Market,Cutoff=d.day.iloc[i-1],Step=j+1,
                    Estimated=dt,Observed=d.day.iloc[i+j],Actual=y[i+j],**{k:v[j] for k,v in pred.items()}))
        print(r.Crop,r.Market,flush=True)
    test = pd.DataFrame(rows)
    test.to_csv(out/'predictions.csv',index=False)
    names = list(pred)
    errors = test[names].sub(test.Actual,axis=0).abs()
    scores = errors.groupby([test.Crop,test.Market]).mean()
    scores['Best MAE'] = scores.idxmin(axis=1)
    scores['Gain percent'] = 100*(1-scores.Expanded/scores.Original)
    scores.round(3).to_csv(out/'comparison.csv')
    print(scores.round(2).to_string())
    print('Exact dates:',sum(test.Estimated==test.Observed),len(test))


if __name__=='__main__':
    run()
