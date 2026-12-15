"""Audit all non-deployed pairs. Optional isolated training, never deploys."""
import argparse
import csv
import sys
from pathlib import Path
from datetime import datetime, timedelta, timezone
import pandas as pd

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
sys.path.insert(0,str(ROOT))
from agents.price_forecasting import forecast_calendar_adapter as cal
from agents.price_forecasting.training import train_multi_series as train
from market_intelligence.src.live_prices import validated_csv

DATA = ROOT/'market_intelligence/data'


def assess(crop, district, name, g, day):
    market = name.removesuffix(' APMC')
    prices = g.groupby('Arrival_Date').Modal_Price.median()
    prices.index = pd.to_datetime(prices.index)
    prices = prices.sort_index()
    dates = prices.index
    latest = dates[-1]
    span = (latest-dates[0]).days
    age = (day-latest).days
    short = max(0,train.MIN_OBSERVATIONS-len(prices))
    span_short = max(0,train.MIN_SPAN_DAYS-span)
    row = dict(Crop=crop,District=district,Market=market,Days=len(prices),Span=span,
               Latest=latest.date(),Age=age,Days_short=short,Span_short=span_short,
               Training_eligible=not(short or span_short),Calendar='Unavailable',
               Missed=None,Fresh=False,Stage_ready=False)
    try:
        identity = cal.get_calendar_identity(market)
        if identity != (district,name):
            raise ValueError(f"Verify identity {identity}")
        row['Calendar'] = cal.get_calendar_status(market)
        missed = cal.count_expected_sessions_since(market,latest,as_of=day.date())
        row.update(Missed=missed,Fresh=age<=14 and missed<=2)
    except (KeyError,ValueError,RuntimeError) as err:
        row['Reason'] = str(err)
        return row,[]
    row['Stage_ready'] = row['Training_eligible'] and row['Fresh']
    row['Reason'] = ('Insufficient training history' if not row['Training_eligible']
                     else 'Freshness check failed' if not row['Fresh'] else 'Ready for offline training')
    # A comparison, never a fallback for the selling optimizer.
    results = []
    if len(prices)>=60 and span>=365:
        for i in range(len(prices)-1, max(29,len(prices)-57), -7):
            cutoff = dates[i-1]
            targets = cal.get_next_open_selling_dates(market,cutoff,7)
            if targets[-1]>latest:
                continue
            prior = prices.iloc[:i]
            for dt in targets:
                if dt in prices.index:
                    results.append(dict(Crop=crop,Market=market,Cutoff=cutoff.date(),Target=dt.date(),
                        Actual=prices.loc[dt],Naive=prior.iloc[-1],Median7=prior.tail(7).median()))
    row['Matched'] = len(results)
    if results:
        q = pd.DataFrame(results)
        for label in ['Naive','Median7']:
            row[label+'_MAE'] = round((q[label]-q.Actual).abs().mean(),2)
    return row,results


def stage(row,g,folder):
    train.MODELS_DIR = folder
    group = g.groupby('Arrival_Date',as_index=False).Modal_Price.median()
    group.columns = ['arrival_date','modal_price']
    group.arrival_date = pd.to_datetime(group.arrival_date)
    summary,blocks,pred = train.process_series(row['Crop'],row['Market'],group)
    if not summary or not pred:
        raise ValueError('Training failed')
    for name,rows in [('summary',[summary]),('blocks',blocks),('predictions',pred)]:
        pd.DataFrame(rows).to_csv(folder/(name+'.csv'),index=False)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--as-of',default=datetime.now(timezone(timedelta(hours=5,minutes=30))).date().isoformat())
    parser.add_argument('--stage',action='store_true')
    args = parser.parse_args()
    day = pd.Timestamp(args.as_of).normalize()
    if day.date()>datetime.now(timezone(timedelta(hours=5,minutes=30))).date():
        parser.error('Cannot use a future cutoff')
    data = validated_csv(pd.read_csv(DATA/'combined_mandi_master.csv'),day.date().isoformat())
    active = {(r['Commodity'],cal.get_master_market_name(r['Market']).removesuffix(' APMC')) for r in cal.active_series()}
    rows,tests = [],[]
    for (crop,district,name),g in data.groupby(['Commodity','District','Market']):
        if (crop,name.removesuffix(' APMC')) in active:
            continue
        row,points = assess(crop,district,name,g,day)
        rows.append(row)
        tests.extend(points)
        if args.stage and row['Stage_ready']:
            import tempfile
            folder = Path(tempfile.mkdtemp(dir=OUT,prefix='candidate_'))
            stage(row,g,folder)
            print('Review only:',folder)
    df = pd.DataFrame(rows).sort_values(['Days_short','Span_short','Age'])
    df.to_csv(OUT/'coverage.csv',index=False,encoding='utf-8-sig')
    pd.DataFrame(tests).to_csv(OUT/'baseline_tests.csv',index=False)
    print('As of',day.date(),'uncovered',len(df),'eligible',df.Training_eligible.sum(),
          'age<=14',sum(df.Age<=14),'fresh',df.Fresh.sum(),'stage ready',df.Stage_ready.sum())
    print(df.Calendar.value_counts(),len(tests))
    print(df[df.Fresh].head(7).to_string(index=False))


if __name__=='__main__':
    main()
