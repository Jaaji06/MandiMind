"""Walk forward on historical observation dates. Run as a module from project root."""
import numpy as np
import pandas as pd
from agents.price_forecasting import risk_assessment_agent as r
from agents.price_forecasting.forecast_calendar_adapter import active_series, get_master_market_name


def run():
    master = r.load_master_data()
    h = pd.read_csv(r.HOLDOUT_FILES[0], parse_dates=["Arrival_Date"])
    rows = []
    for entry in active_series():
        crop, market, model = (entry[k] for k in ("Commodity", "Market", "Selected_Model"))
        data = master[(master.commodity_key == r.normalise_name(crop)) &
                      (master.market_key == r.normalise_name(get_master_market_name(market)))]
        hold = h[(h.Commodity == crop) & (h.Market == market)].sort_values("Arrival_Date")
        # Only errors observable at the cutoff can enter model confidence.
        for i in range(19, len(hold)-7, 14):
            prior = hold.iloc[:i+1]
            date = prior.Arrival_Date.iloc[-1]
            past = data[data.date <= date]
            future = data[data.date > date].iloc[:7]
            if len(past) < 90 or len(future) < 7 or past.date.iloc[-1] != date:
                continue
            def error(name):
                return (prior.Actual_Price - prior[name+"_Prediction"]).abs().mean()
            f, _ = r.compare_model(model, error(model), error("Naive"))
            quality = r.calculate_data_reliability(past, market, as_of=date)
            d = {"GOOD":"LOW","MODERATE":"MEDIUM","POOR":"HIGH"}[quality["reliability_level"]]
            trend = r.calculate_trend(past)["trend"]
            move = (future.price / past.price.iloc[-1] - 1).abs().max()
            actual = 3 if move >= .10 else 2 if move >= .05 else 1
            for window in (0, 30, 60, 90):
                v = r.calculate_volatility(past.tail(window) if window else past)
                p = v["volatility_level"]
                if p == "LOW" and trend in ("INCREASING","DECREASING"):
                    p = "MEDIUM"
                for policy, label in [("max",r.get_risk_level(p,d,f)),
                                      ("weighted",r.weighted_candidate(p,d,f,v))]:
                    score = r.LEVEL_SCORE[label]
                    rows.append(dict(crop=crop,market=market,date=date,window=window or "full",
                                     policy=policy,actual=actual,predicted=score,
                                     error=abs(score-actual),miss=int(actual==3 and score<3)))
    result = pd.DataFrame(rows)
    result.to_csv(r.RESULTS_DIR/"risk_backtest.csv",index=False)
    table = result.groupby(["window","policy"]).agg(cases=("actual","size"),
            mean_absolute_grade_error=("error","mean"),missed_high=("miss","sum"),
            high_events=("actual",lambda x: (x==3).sum()))
    print(result.groupby(["crop","market"]).ngroups, "series")
    print(table.to_string())


if __name__ == "__main__":
    run()
