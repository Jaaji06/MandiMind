"""Optional historical price bands. Never used by the selling optimizer."""
import csv
from datetime import date
from functools import lru_cache
import math
from pathlib import Path

TABLE = Path(__file__).parent/'results/multi_series/price_intervals.csv'


def key(crop, market, model, step):
    return (crop.strip().casefold(),market.strip().casefold().removesuffix(' apmc'),model,int(step))


@lru_cache(maxsize=1)
def load(path, modified):
    with path.open(encoding='utf-8-sig', newline='') as source:
        return {key(r['crop'],r['market'],r['model'],r['step']):r for r in csv.DictReader(source)}


def attach(result, market):
    if not result['is_actionable'] or result['data_status'] != 'RECENT':
        return
    try:
        table = load(TABLE,TABLE.stat().st_mtime_ns)
        last = date.fromisoformat(str(result['latest_historical_date'])[:10])
    except (OSError, csv.Error, TypeError, KeyError, ValueError):
        return
    for point in result['forecast']:
        step = point['forecast_step'] + result['forecast_bridged_sessions']
        row = table.get(key(result['commodity'], market, result['selected_model'], step))
        if not row:
            continue
        try:
            n, tests = int(row['calibration']), int(row['tested'])
            hits = int(float(row['hits']))
            width = float(row['radius'])
            price = point['predicted_modal_price']
            age = (last-date.fromisoformat(row['through'])).days
            if (n < 30 or tests < 10 or not 0 <= hits <= tests or not 0 <= age <= 30
                    or not math.isfinite(width) or width <= 0 or not math.isfinite(price+width)):
                continue
            point['interval'] = dict(lower=max(0,round(price-width,2)),upper=round(price+width,2),
                target_pct=90,coverage_pct=round(100*hits/tests,1),tested=tests,
                calibration=n,through=row['through'],model_step=step)
        except (KeyError, ValueError, TypeError, OverflowError):
            continue
