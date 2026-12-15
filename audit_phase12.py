"""Recalculate historical error and a controlled net-return comparison. Run from project root."""
from pathlib import Path
import pandas as pd
import numpy as np
from profit_optimisation.test_recommendation_engine import COMMON_PARAMETERS, MANDIS, generate_recommendation

base = Path("agents/price_forecasting/results/multi_series")
out = Path("phase12/current")
out.mkdir(parents=True,exist_ok=True)
keys = ["Commodity","Market"]
models = pd.read_csv(base/"multi_series_model_summary.csv")
actual = pd.read_csv(base/"multi_series_holdout_predictions.csv")
pred = actual.merge(models[keys+['Selected_Model']],on=keys,validate='many_to_one',how='left')
assert pred.Selected_Model.isin(['Naive','XGBoost']).all()
assert not pred.duplicated(keys+['Arrival_Date']).any()
assert pred.Actual_Price.gt(0).all() and len(pred)==models.Holdout_Observations.sum()
pred["Selected_Prediction"] = np.where(pred.Selected_Model.eq("Naive"), pred.Naive_Prediction,pred.XGBoost_Prediction)
def score(group):
    row = {"Observations":len(group)}
    for name in ["Selected","Naive","XGBoost"]:
        err = group[name+"_Prediction"] - group.Actual_Price
        assert np.isfinite(err).all()
        row[name+"_MAE"]=err.abs().mean()
        row[name+"_RMSE"]=np.sqrt((err**2).mean())
        row[name+"_MAPE_pct"]=100*(err.abs()/group.Actual_Price).mean()
    return row
print(score(pred))
scores = pd.DataFrame([dict(zip(keys,k),**score(v)) for k,v in pred.groupby(keys)])
for name in ["Naive","XGBoost"]:
    check=scores.merge(models,on=keys, validate='one_to_one')
    assert np.allclose(check[name+'_MAE'],check['Holdout_'+name+'_MAE'],atol=.01)
print("Selected wins, losses, ties vs naive", (scores.Selected_MAE<scores.Naive_MAE).sum(),(scores.Selected_MAE>scores.Naive_MAE).sum(),(scores.Selected_MAE==scores.Naive_MAE).sum())
f=pd.read_csv(base/"forecasting_interface_test.csv")
risk=pd.read_csv(base/"risk_assessment_batch_test.csv")
detail=f.merge(risk[keys+['Overall_Risk','Test_Status']],on=keys,validate='one_to_one').merge(scores,on=keys,validate='one_to_one')
assert len(detail)==len(models)==len(f)==len(risk)
assert detail.Status.eq('PASS').all() and detail.Test_Status.eq('PASS').all()
detail.round(3).to_csv(out/'series.csv',index=False)
detail[detail.Is_Actionable].round(3).to_csv(out/'actionable.csv',index=False)
raw=pd.read_csv('market_intelligence/data/combined_mandi_master.csv')
raw.Arrival_Date=pd.to_datetime(raw.Arrival_Date,format='%d/%m/%Y')
print("Master",len(raw),raw.Arrival_Date.max(),raw.Arrival_Date.value_counts().sort_index().tail(4))
rows=[]
for crop,g in raw.groupby('Commodity'):
    w=detail[detail.Commodity==crop]
    z=pred[pred.Commodity==crop]
    rows.append(dict(Crop=crop,Last_record=g.Arrival_Date.max().date(),Series=len(w),Actionable=int(w.Is_Actionable.sum()),**(score(z) if len(z) else {})))
rows.append(dict(Crop='All observations',Series=len(f),Actionable=f.Is_Actionable.sum(),**score(pred)))
pd.DataFrame(rows).round(3).to_csv(out/'crop_metrics.csv',index=False)
# Fixed simulated prices. Compare only the same set of eligible immediate options.
cases=[]
for q in [1,5,10]:
    markets=[dict(v) for v in MANDIS]
    markets[1]['current_modal_price']=3650
    result=generate_recommendation(mandis=markets,forecasts_by_mandi={},**dict(COMMON_PARAMETERS,quantity_quintals=q))
    opts=result['ranked_selling_options']
    assert len(opts)==2
    high=max(opts,key=lambda o:o['selling_price_per_quintal'])
    best=result['best_selling_option']
    cases.append(dict(Quintals=q,Highest_quote=high['mandi_name'],Quote_net=high['net_profit'],Recommended=best['mandi_name'],Recommended_net=best['net_profit'],Estimated_gain=round(best['net_profit']-high['net_profit'],2)))
pd.DataFrame(cases).to_csv(out/'simulated_comparison.csv',index=False)
print(pd.DataFrame(cases).to_string(index=False))
