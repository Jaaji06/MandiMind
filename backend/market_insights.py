from functools import lru_cache
from pathlib import Path
from fastapi import APIRouter, HTTPException
from market_intelligence.src.live_prices import today, validated_csv

router = APIRouter()
path = Path("market_intelligence/data/combined_mandi_master.csv")


@lru_cache(1)
def latest(mtime, day):
    import pandas as pd


    df = validated_csv(pd.read_csv(path), day)
    df = df.drop_duplicates(["Commodity", "District", "Market"], keep="last")
    rows = {}
    for _, r in df.iterrows():
        v = float(r.Modal_Price)
        rows.setdefault(r.Commodity.strip(), []).append(
            dict(
                mandi=r.Market,
                district=r.District,
                date=r.Arrival_Date,
                price=v,
                source=r.Data_Source,
            )
        )
    return rows


@router.get("/api/markets")
def markets(crop: str):
    try:
        return latest(path.stat().st_mtime_ns, today()).get(crop, [])[::-1]
    except (OSError, ValueError, KeyError, AttributeError):
        raise HTTPException(503, "Market dataset unavailable")
