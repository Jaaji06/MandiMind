import os
from fastapi import APIRouter, HTTPException, Query
from . import geocoding as geo
from .graph import catalog

router = APIRouter()


@router.get("/api/locations/search")
def search(district: str, q: str = Query(min_length=3, max_length=120)):
    try:
        if district not in catalog()["districts"] or len(q.strip()) < int(
            os.getenv("GEOCODING_MIN_QUERY_LENGTH", "3")
        ):
            raise HTTPException(422, "Check location")
    except OSError:
        raise HTTPException(503, "Market dataset unavailable")
    return geo.search(q.strip(), district)


@router.get("/api/locations/resolve")
def resolve(district: str, id: str = Query(pattern="^[a-f0-9]{64}$")):
    return geo.resolve(id, district)
