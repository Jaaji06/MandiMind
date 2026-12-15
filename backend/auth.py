import os
from uuid import UUID
import httpx
from fastapi import Depends, Header, HTTPException
from . import history


def configured():
    return (
        history.enabled()
        and os.getenv("ENABLE_AUTH", "").lower() == "true"
        and os.environ["SUPABASE_URL"].startswith("https://")
    )


def identity(authorization: str | None = Header(None)):
    if authorization is None:
        return None
    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "bearer" or not token or " " in token or not token.isascii():
        raise HTTPException(401, "Invalid token")
    if not configured():
        raise HTTPException(503, "Accounts unavailable")
    try:
        response = httpx.get(
            os.environ["SUPABASE_URL"].rstrip("/") + "/auth/v1/user",
            headers={
                "apikey": os.getenv("SUPABASE_PUBLISHABLE_KEY") or history.server_key(),
                "Authorization": "Bearer " + token,
            },
            timeout=6,
        )
        if response.status_code in (400, 401, 403):
            raise HTTPException(401, "Session expired")
        user = response.raise_for_status().json()
        if user.get("is_anonymous") or not user.get("phone_confirmed_at"):
            raise HTTPException(403, "Phone verification required")
        return str(UUID(user["id"]))
    except (httpx.HTTPError, ValueError, KeyError, TypeError, AttributeError):
        raise HTTPException(503, "Accounts unavailable") from None


def required(user=Depends(identity)):
    if not user:
        raise HTTPException(401, "Sign in required")
    return user
