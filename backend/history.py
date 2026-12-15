import hashlib
import os

import httpx


def server_key():
    return os.getenv("SUPABASE_SECRET_KEY") or os.getenv("SUPABASE_SERVICE_ROLE_KEY", "")


def db_headers(key):
    headers = {"apikey": key}
    if not key.startswith("sb_secret_"):
        headers["Authorization"] = "Bearer " + key
    return headers


def enabled():
    return (os.getenv("ENABLE_PERSISTENCE", "").lower() == "true"
            and bool(os.getenv("SUPABASE_URL") and server_key())
            and not server_key().startswith("sb_publishable_"))


def summary(s):
    r = s["data"]["analytical_result"]
    b = r.get("best_selling_option") or {}
    # Explicit allowlist. Never store raw result, inputs, routes or nested exclusions.
    return dict(
        analysis_id=s["analysis_id"],
        created_at=s["created_at"],
        mode=s["request"]["mode"],
        crop=r["crop"],
        district=r["farmer_district"],
        status=r["status"],
        mandi=b.get("mandi_name"),
        profit=b.get("net_profit"),
        reliability=s["reliability"],
        explanation=s["explanation"],
        source=s["source"],
    )


def owner(token):
    return hashlib.sha256(token.encode()).hexdigest()


def db(token, row=None, user=None):
    field, value = ("user_id", user) if user else ("owner_hash", owner(token))
    url = os.environ["SUPABASE_URL"].rstrip("/") + "/rest/v1/mandimind_history"
    if not url.startswith("https://"):
        raise ValueError()
    headers = db_headers(server_key())
    with httpx.Client(headers=headers, timeout=5) as c:
        if row:
            c.post(
                url,
                json={"id": row["analysis_id"], field: value, "summary": row},
            ).raise_for_status()
        else:
            response = c.get(
                url,
                params={
                    field: "eq." + value,
                    "select": "summary",
                    "order": "created_at.desc",
                    "limit": 30,
                },
            )
            return [v["summary"] for v in response.raise_for_status().json()]
