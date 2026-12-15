"""Offline seven-session validation. Run after phase3/experiment.py."""
from pathlib import Path
import sys
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor, ExtraTreesRegressor
from scipy.signal import lfilter
from scipy.optimize import minimize_scalar

out = Path(__file__).resolve().parent
root = out.parents[1]
sys.path.insert(0,str(out.parent/'phase3'))
from experiment import design, get_master_market_name, get_next_open_selling_dates

models = ['Naive','Original','Expanded','RandomForest','ExtraTrees','ETS_ANN','ARIMA_110']
keys = ['Crop','Market']


def statistical(y):
    # ETS(A,N,N) with first observation initialization and training-only SSE.
    def smooth(alpha):
        return lfilter([alpha],[1,alpha-1],y,zi=[(1-alpha)*y[0]])[0]
    fit = minimize_scalar(lambda a: np.square(y[1:]-smooth(a)[:-1]).sum(),
                          bounds=(.001,.999),method='bounded')
    assert fit.success
    # Conditional least squares, no drift, stationary AR coefficient on differences.
    diff = np.diff(y)
    denom = diff[:-1] @ diff[:-1]
    phi = np.clip((diff[1:] @ diff[:-1])/denom,-.999,.999) if denom else 0.
    return np.repeat(smooth(fit.x)[-1],7), y[-1]+np.cumsum(diff[-1]*phi**np.arange(1,8))


def forest(cls,hist,dates):
    y = hist.Modal_Price.to_numpy()
    model = cls(n_estimators=64,min_samples_leaf=3,max_features=.85,n_jobs=1,random_state=42)
    model.fit(design(hist,False).iloc[14:],y[14:])
    history = hist.copy()
    values = []
    for day in dates:
        history.loc[len(history),'day'] = day
        val = float(model.predict(design(history,False).tail(1))[0])
        history.loc[len(history)-1,'Modal_Price'] = val
        values.append(val)
    return values


def run():
    phase = pd.read_csv(out.parent/'phase3/predictions.csv',parse_dates=['Cutoff','Estimated','Observed'])
    master = pd.read_csv(root/'market_intelligence/data/combined_mandi_master.csv')
    master['day'] = pd.to_datetime(master.Arrival_Date,format='%d/%m/%Y')
    all_rows = []
    for (crop,market),g in phase.groupby(keys):
        name = get_master_market_name(market).removesuffix(' APMC')+' APMC'
        d = master[(master.Commodity==crop)&(master.Market==name)&(master.Modal_Price>0)].sort_values('day').reset_index(drop=True)
        assert d.day.is_unique and g.Cutoff.nunique()==8
        split = sorted(g.Cutoff.unique())[5]
        for cutoff,block in g.groupby('Cutoff'):
            b = block.sort_values('Step').copy()
            dates = get_next_open_selling_dates(market,cutoff,7)
            assert list(b.Estimated)==dates and min(dates)>cutoff
            hist = d[d.day<=cutoff].copy()
            y = hist.Modal_Price.to_numpy()
            assert np.allclose(b.Naive,y[-1])
            b['RandomForest'] = forest(RandomForestRegressor,hist,dates)
            b['ExtraTrees'] = forest(ExtraTreesRegressor,hist,dates)
            b['ETS_ANN'],b['ARIMA_110'] = statistical(y)
            b['Quote'] = b.Estimated.map(d.set_index('day').Modal_Price)
            b['Partition'] = 'test' if cutoff>=split else np.where(b.Estimated<=split,'validation','purged')
            all_rows.append(b.drop(columns=['Observed','Actual']))
        print(crop,market,flush=True)
    data = pd.concat(all_rows,ignore_index=True)
    assert len(data)==896 and np.isfinite(data[models]).all().all()
    data.to_csv(out/'forecasts.csv',index=False)
    report = []
    metrics = []
    for pair,g in data.groupby(keys):
        groups = {}
        for part in ('validation','test'):
            q = g[(g.Partition==part)&g.Quote.notna()]
            err = q[models].sub(q.Quote,axis=0)
            groups[part] = (len(q),err.abs().mean())
            for model in models:
                metrics.append([*pair,part,model,len(q),err[model].abs().mean(),
                                np.sqrt(err[model].pow(2).mean()),100*(err[model].abs()/q.Quote).mean()])
        nv,v = groups['validation']
        nt,t = groups['test']
        pick = v.idxmin() if nv else 'None'
        assert not set(g[g.Partition=='validation'].Estimated)&set(g[g.Partition=='test'].Estimated)
        # Last three origins are never used to choose a model.
        report.append([*pair,nv,nt,pick,t.get(pick,np.nan),t.Original,t.Naive,
                       (1-t.get(pick,np.nan)/t.Original)*100 if t.Original else np.nan,
                       'Limited' if nv<14 or nt<10 else 'Review'])
    summary = pd.DataFrame(report,columns=keys+['Validation quotes','Test quotes','Selected','Selected MAE','Original MAE','Naive MAE','Gain pct','Evidence'])
    summary.round(3).to_csv(out/'selection.csv',index=False)
    pd.DataFrame(metrics,columns=keys+['Partition','Model','Quotes','MAE','RMSE','MAPE pct']).round(3).to_csv(out/'metrics.csv',index=False)
    print(summary.round(2).to_string(index=False))


if __name__=='__main__':
    run()
