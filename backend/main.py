import os
import threading

from dotenv import load_dotenv

load_dotenv("backend/.env")
from fastapi import FastAPI, Depends, Header, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from . import history, auth, profile, assistant
from . import locations, market_insights
from .graph import Demo, Farmer, catalog, workflow

app = FastAPI(title="MandiMind", dependencies=[Depends(auth.identity)])
app.include_router(assistant.router)
app.include_router(profile.router)
app.include_router(locations.router)
app.include_router(market_insights.router)


@app.middleware("http")
async def private(request, call_next):
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    return response


app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv(
        "CORS_ALLOWED_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
    ).split(","),
    allow_methods=["GET", "POST", "PUT"],
    allow_headers=["Content-Type", "X-Session", "Authorization"],
)
gate = threading.Lock()
session = Header(alias="X-Session", pattern="^[0-9a-f]{64}$")


class Response(BaseModel):
    contacts: dict
    analytical_result: dict
    inputs: dict
    markets: list[dict]
    forecasts: dict
    breakdown: dict
    summary: dict
    persistence: str
    steps: list[str]


@app.exception_handler(RequestValidationError)
async def invalid(req, exc):
    return JSONResponse(
        status_code=422,
        content={
            "detail": "Check fields: "
            + ", ".join(
                dict.fromkeys(
                    str(e["loc"][-1]) for e in exc.errors() if "Demo" not in e["loc"]
                )
            )
        },
    )


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/api/catalog")
def choices() -> dict[str, list[str]]:
    try:
        return catalog()
    except Exception:
        raise HTTPException(503, "Market dataset unavailable.")


@app.post("/api/recommendation")
def recommend(
    body: Farmer | Demo, token: str = session, user=Depends(auth.identity)
) -> Response:
    if not gate.acquire(False):
        raise HTTPException(409, "An analysis is running. Please try again shortly.")
    try:
        state = workflow.invoke(
            {"request": body.model_dump(mode="json"), "token": token, "user": user}
        )
        if state.get("error"):
            raise HTTPException(state["error"], state["reason"])
        return Response(**state["response"], contacts=assistant.enrich(state["response"]))
    finally:
        gate.release()


@app.get("/api/history")
def records(token: str = session, user=Depends(auth.identity)):
    if user:
        raise HTTPException(403, "Use account history")
    if not history.enabled():
        return dict(available=False, items=[])
    try:
        return dict(available=True, items=history.db(token))
    except Exception:
        return dict(available=False, items=[])
