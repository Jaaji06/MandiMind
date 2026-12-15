"""Score only prices observed on the estimated calendar date."""
from pathlib import Path
import pandas as pd
import sys
out = Path(__file__).resolve().parent
root = out.parents[1]
sys.path.insert(0,str(root))
from agents.price_forecasting.forecast_calendar_adapter import get_master_market_name

p = pd.read_csv(out/'predictions.csv')
p['APMC'] = p.Market.map(lambda x:get_master_market_name(x).removesuffix(' APMC')+' APMC')
d = pd.read_csv(root/'market_intelligence/data/combined_mandi_master.csv')
d['Estimated'] = pd.to_datetime(d.Arrival_Date,format='%d/%m/%Y').dt.strftime('%Y-%m-%d')
d = d.rename(columns={'Commodity':'Crop','Market':'APMC'})
keys = ['Crop','APMC','Estimated']
m = p.merge(d[keys+['Modal_Price']],on=keys,how='left',validate='many_to_one')
assert (m.Cutoff<m.Estimated).all()
labels = ['Naive','Original','Expanded']
scores = m[labels].sub(m.Modal_Price,axis=0).abs().groupby([m.Crop,m.Market]).mean()
scores['Matched'] = m.groupby(['Crop','Market']).Modal_Price.count()
scores['Total'] = m.groupby(['Crop','Market']).size()
scores['Expanded gain percent'] = 100*(1-scores.Expanded/scores.Original)
scores.round(3).to_csv(out/'calendar_comparison.csv')
print(scores.round(2).to_string())
print('Matched',scores.Matched.sum(),len(m))
print('Better',sum(scores.Expanded<scores.Original),'beats both',sum(scores.Expanded<scores[['Original','Naive']].min(axis=1)))
