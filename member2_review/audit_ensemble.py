"""Reproduce the 14 December 2026 snapshot using archived forecasts. No model writes."""
import pandas as pd,numpy as np,sys,json
from pathlib import Path
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
from agents.price_forecasting.forecast_calendar_adapter import get_master_market_name as canon
f=root/'agents/price_forecasting'
p=f/'results/multi_series'
d=pd.read_csv(root/'market_intelligence/data/combined_mandi_master.csv')
d['Market']=d.Market.str.replace(r' APMC$','',regex=True)
d['day']=pd.to_datetime(d.Arrival_Date,format='%d/%m/%Y')
d=d[(d.Modal_Price>0)&(d.day<='2026-12-14')]
k=['Crop','Market']
d=d.rename(columns={'Commodity':'Crop'})
a=d.groupby(k).agg(District=('District','first'),Days=('day','nunique'),First=('day','min'),Latest=('day','max')).reset_index()
a['Span']=(a.Latest-a.First).dt.days
a['Eligible']=(a.Days>=300)&(a.Span>=365)
r=pd.read_csv(f/'results/series_review.csv')
r['Market']=r.Market.map(canon).str.replace(r' APMC$','',regex=True)
a=a.merge(r[k+['Model','Actionable','Reliability']],how='outer',on=k,validate='1:1')
print(len(d),len(a),pd.crosstab(a.Eligible,a.Model.fillna('missing')),a.Days.isna().sum())
print(a[(a.Model.isna()&a.Eligible)|(a.Crop.eq('Maize')&a.Market.eq('Channagiri'))].head(12))
print(a[a.Model.isna()].nlargest(5,'Days').iloc[:,:6])
print(a[a.Model.isna()&a.Latest.ge('2026-11-30')].shape)
a['Days short']=(300-a.Days).clip(lower=0)
a['Span short']=(365-a.Span).clip(lower=0)
a['Age days']=(pd.Timestamp('2026-12-14')-a.Latest).dt.days
a['First']=a.First.dt.strftime('%Y-%m-%d')
a['Latest']=a.Latest.dt.strftime('%Y-%m-%d')
h=pd.read_csv(p/'multi_series_holdout_predictions.csv').rename(columns={'Commodity':'Crop'})
s=pd.read_csv(p/'multi_series_model_summary.csv').rename(columns={'Commodity':'Crop'})
meta={}
for path in (f/'models/multi_series').glob('*_metadata.json'):
 m=json.loads(path.read_text());meta[m['commodity'],m['market']]=m
rows=[]
for (c,m),g in h.groupby(k):
 g=g.sort_values('Arrival_Date')
 assert not g.Arrival_Date.duplicated().any()
 model=meta[c,m]['selected_model']
 z=s[(s.Crop==c)&(s.Market==m)].iloc[0]
 assert model==z.Selected_Model
 x,n,y=[g[t].to_numpy() for t in ['XGBoost_Prediction','Naive_Prediction','Actual_Price']]
 assert np.isfinite([x,n,y]).all()
 i=len(g)*2//3
 loss=lambda pred:np.abs(y-pred)
 weight=min([0,.25,.5,.75,1],key=lambda w:loss(n+w*(x-n))[:i].mean())
 base=x if model=='XGBoost' else n
 orig=loss(base)[i:].mean();alt=loss(n+weight*(x-n))[i:].mean()
 rows.append([c,canon(m),model,len(g),loss(x).mean(),loss(n).mean(),100*(loss(x).mean()/loss(n).mean()-1),weight,len(g)-i,orig,alt,100*(1-alt/orig)])
b=pd.DataFrame(rows,columns=k+['Model','Holdout rows','XGB MAE','Naive MAE','XGB excess %','XGB weight','Later rows','Original MAE','Trial MAE','Gain %']).merge(a[k+['Actionable','Reliability']],on=k,validate='1:1')
assert len(b)==len(s)
poor=b[b.Reliability=='POOR'].sort_values(['Actionable','XGB excess %'],ascending=False)
print(poor.iloc[:5].to_string(index=False))
for q in [b,poor]:print(len(q), (q['Gain %']>1e-8).sum(),(q['Gain %']< -1e-8).sum(),q['Gain %'].median(),q.Actionable.sum())
print('recent missing',a[(a.Model.isna())&(a['Age days']<=14)].nlargest(6,'Days')[k+['Days','Latest']])
for name,frame in [('Coverage',a),('Missing',a[a.Model.isna()].sort_values('Days',ascending=False)),('Priority',poor),('Trials',b)]:frame.to_csv(root/'member2_review'/(name+'.csv'),index=False,float_format='%.3f')
