"""Keep provider keys server-side. Cache public place results, never GPS positions."""

from collections import OrderedDict
from hashlib import sha256
from threading import Lock
from time import monotonic
from urllib.parse import urlencode, quote
from functools import lru_cache
from pathlib import Path
import os
import re
import httpx
from fastapi import HTTPException


class Photon:
    def request(self, query):
        return os.getenv("PHOTON_BASE_URL", "https://photon.komoot.io").rstrip(
            "/"
        ) + "/api/", dict(q=query, limit=15, bbox="74,11.4,78.7,18.6", lang="en")


class Geoapify:
    def request(self, query):
        key = os.getenv("GEOAPIFY_API_KEY")
        if not key:
            raise ValueError()
        return "https://api.geoapify.com/v1/geocode/autocomplete", dict(
            text=query, filter="countrycode:in", limit=15, apiKey=key, lang="en"
        )


providers = {"geoapify": Geoapify(), "photon": Photon()}
cache = OrderedDict()
lock = Lock()
next_request = 0
aliases = {
    "belagavi": ["belgaum"],
    "bengaluru": [
        "bangalore",
        "bengaluru urban",
        "bengaluru rural",
        "bangalore rural",
        "bangalore urban",
    ],
    "mysuru": ["mysore"],
    "hubballi": ["hubli", "dharwad"],
    "shivamogga": ["shimoga"],
    "ramanagara": ["ramanagaram", "bengaluru south"],
    "chikkaballapur": ["chikballapur", "chikkaballapura"],
    "vijayapura": ["bijapur"],
    "davanagere": ["davangere"],
}


def inside(lat, lon):
    return 11.4 <= lat <= 18.6 and 74 <= lon <= 78.7


def parse(features, district):
    items = {}
    key = district.casefold()
    for f in features:
        try:
            p = f["properties"]
            lon, lat = map(float, f["geometry"]["coordinates"])
            if (
                not inside(lat, lon)
                or (p.get("countrycode") or p.get("country_code") or "").lower() != "in"
                or p.get("state", "").casefold() not in ("karnataka", "ಕರ್ನಾಟಕ")
            ):
                continue
            if p.get("osm_key") and p["osm_key"] not in {"place", "boundary"}:
                continue
            if p.get("result_type") in {
                "street",
                "building",
                "amenity",
                "postcode",
                "country",
                "state",
            }:
                continue
            area = p.get("county") or p.get("state_district") or p.get("district") or ""
            subdistrict = bool(re.search(r" (taluk|taluka|tehsil)$", area, re.I))
            # OSM often gives a taluk in county. Never present this as verified district evidence.
            if subdistrict and p.get("state_district"):
                area = p["state_district"]
                subdistrict = False
            norm = re.sub(" district$", "", area.casefold().strip())
            if norm and not subdistrict and norm not in [key, *aliases.get(key, [])]:
                continue
            name = p.get("name") or p.get("village") or p.get("city") or p.get("town")
            if not name:
                continue
            label = ", ".join(
                dict.fromkeys(
                    filter(
                        None,
                        [name, p.get("city"), area, p.get("postcode"), "Karnataka"],
                    )
                )
            )
            uid = sha256(f"{district}|{label}|{lat}|{lon}".encode()).hexdigest()
            items[uid] = dict(
                id=uid,
                name=name[:120],
                display_name=label,
                district=None if subdistrict else (area or None),
                state="Karnataka",
                country="India",
                latitude=lat,
                longitude=lon,
            )
        except (TypeError, ValueError, KeyError, AttributeError):
            continue
    return sorted(items.values(), key=lambda x: not x["district"])[:6]


# GeoNames town centres are suggestions only. Never substitute a mandi for a farm.
SPELLINGS = {
    "bhadravathi": "bhadravati", "ಭದ್ರಾವತಿ": "bhadravati",
    "channagiri": "channagiri", "ಚನ್ನಗಿರಿ": "channagiri",
    "gowribidanur": "gauribidanur", "gowribidanuru": "gauribidanur",
    "gauribidanuru": "gauribidanur", "ಗೌರಿಬಿದನೂರು": "gauribidanur",
    "davangere": "davanagere", "shimoga": "shivamogga",
    "bangalore": "bengaluru", "mysore": "mysuru", "hubli": "hubballi",
}


def place_key(text):
    raw = re.sub(r"[ .'-]", "", text.casefold())
    return SPELLINGS.get(raw, raw)


@lru_cache(maxsize=1)
def local_index():
    path = Path(__file__).resolve().parents[1] / "market_intelligence/data/karnataka_places.tsv"
    index = {}
    with path.open(encoding="utf-8") as file:
        for line in file:
            if line.startswith("#"):
                continue
            district, name, lat, lon, pop = line.strip().split("\t")
            if inside(float(lat), float(lon)):
                index.setdefault(district, []).append((place_key(name), -int(pop), name, lat, lon))
    return index


def nearby_names(q, district):
    key = place_key(q)
    if len(key) < 3:
        return []
    try:
        places = local_index().get(district, ())
    except (OSError, ValueError):
        return []
    matches = sorted((k != key, pop, name, lat, lon)
                     for k, pop, name, lat, lon in places if k.startswith(key))
    result = []
    for _, _, name, lat, lon in matches[:6]:
        if name == "Bhadravati":
            name = "Bhadravathi"
        label = f"{name}, {district}, Karnataka ({lat}, {lon}) · GeoNames"
        result.append(dict(id=sha256(label.encode()).hexdigest(), name=name,
                           display_name=label, district=district, state="Karnataka",
                           country="India", latitude=float(lat), longitude=float(lon)))
    return result


def remember(key, rows):
    if rows:
        with lock:
            cache[key] = (monotonic() + int(os.getenv("GEOCODING_CACHE_TTL_SECONDS", "900")), rows)
            cache.move_to_end(key)
            if len(cache) > 256:
                cache.popitem(last=False)
    return rows


def search(q, district):
    global next_request
    provider = os.getenv("GEOCODING_PROVIDER", "photon").lower()
    key = provider, district, q.casefold()
    with lock:
        now = monotonic()
        if key in cache and cache[key][0] > now:
            return cache[key][1]
        limited = now < next_request
        if not limited:
            next_request = now + max(0.2, float(os.getenv("GEOCODING_INTERVAL_SECONDS", "1")))
    local = nearby_names(q, district)
    if limited:
        if local:
            return remember(key, local)
        raise HTTPException(429, "Retry search")

    try:
        url, params = providers[provider].request(f"{q}, {district}, Karnataka, India")
        if not url.startswith("https://"):
            raise ValueError()
        response = httpx.get(
            (
                url + "?" + urlencode(params, quote_via=quote, safe=",")
                if provider == "photon"
                else url
            ),
            params=None if provider == "photon" else params,
            timeout=float(os.getenv("GEOCODING_TIMEOUT_SECONDS", "5")),
            headers={"User-Agent": "MandiMind/1.0"},
        )
        rows = parse(response.raise_for_status().json()["features"], district)
    except (httpx.HTTPError, KeyError, ValueError, TypeError):
        if local:
            return remember(key, local)
        raise HTTPException(503, "Location search unavailable") from None
    if local and not any(place_key(row["name"]) == place_key(q) for row in rows):
        if place_key(local[0]["name"]) == place_key(q):
            rows = local[:1] + rows[:5] if rows else local
    return remember(key, rows or local)


def resolve(uid, district):
    with lock:
        for (_, d, _), (until, items) in cache.items():
            if until > monotonic() and d == district:
                for row in items:
                    if row["id"] == uid:
                        return row
    raise HTTPException(410, "Search again")
