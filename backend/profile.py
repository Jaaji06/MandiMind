from datetime import datetime, timezone
import os
from typing import Literal
import httpx
from fastapi import APIRouter, Depends, HTTPException
from pydantic import Field, model_validator
from . import auth, history
from .graph import Strict, catalog

router = APIRouter()


class Profile(Strict):
    farmer_name: str = Field(default="", max_length=80)
    preferred_language: Literal["en", "kn"] = "en"
    district: str = Field(default="", max_length=100)
    village: str = Field(default="", max_length=120)
    latitude: float | None = Field(None, ge=11.4, le=18.6)
    longitude: float | None = Field(None, ge=74, le=78.7)
    location_consent: bool = Field(False, strict=True)

    @model_validator(mode="after")
    def consent(self):
        if self.location_consent:
            if (
                None in (self.latitude, self.longitude)
                or not self.district
                or not self.village
            ):
                raise ValueError("Missing location")
        elif self.latitude is not None or self.longitude is not None:
            raise ValueError("Consent required")
        return self


def store(user, body=None):
    key = history.server_key()
    url = os.environ["SUPABASE_URL"].rstrip("/") + "/rest/v1/farmer_profiles"
    headers = {
        **history.db_headers(key),
        "Prefer": "resolution=merge-duplicates,return=representation",
    }
    try:
        with httpx.Client(headers=headers, timeout=6) as client:
            if body is None:
                res = client.get(url, params={"user_id": "eq." + user, "limit": 1})
            else:
                res = client.post(
                    url,
                    json={
                        **body.model_dump(),
                        "user_id": user,
                        "updated_at": datetime.now(timezone.utc).isoformat(),
                    },
                )
            rows = res.raise_for_status().json()
            if not rows and body is None:
                return None
            row = rows[0]
            if row["user_id"] != user:
                raise ValueError()
            return Profile(**{k: row[k] for k in Profile.model_fields})
    except (httpx.HTTPError, ValueError, IndexError, KeyError, TypeError):
        raise HTTPException(503, "Profile unavailable") from None


@router.get("/api/config")
def config():
    return {"accounts": auth.configured()}


@router.get("/api/profile")
def load(user=Depends(auth.required)):
    return store(user)


@router.put("/api/profile")
def save(body: Profile, user=Depends(auth.required)):
    try:
        if body.district and body.district not in catalog()["districts"]:
            raise HTTPException(422, "Unsupported district")
    except OSError:
        raise HTTPException(503, "Market dataset unavailable")
    return store(user, body)


@router.get("/api/account/history")
def records(user=Depends(auth.required)):
    try:
        return {"items": history.db(None, user=user), "available": True}
    except Exception:
        raise HTTPException(503, "History unavailable") from None
