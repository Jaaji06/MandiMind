import csv
import json
import os
import subprocess
import sys
import uuid
from datetime import date, datetime, timezone
from functools import lru_cache
from pathlib import Path
from typing import Annotated, Literal, TypedDict

from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator

from . import explain, history, advisory
from .geocoding import inside


class Strict(BaseModel):
    model_config = ConfigDict(
        extra="forbid", allow_inf_nan=False, str_strip_whitespace=True
    )


Cost = Annotated[float, Field(ge=0, le=1e12, strict=True)]
Rate = Annotated[float, Field(ge=0, le=1, strict=True)]


class Farmer(Strict):
    mode: Literal["real"] = "real"
    crop: str
    farmer_district: str
    farmer_location: str = Field(
        min_length=1, max_length=120, pattern=r"^[^\x00-\x1f]+$"
    )
    farmer_coordinates: tuple[
        Annotated[float, Field(ge=-90, le=90, strict=True)],
        Annotated[float, Field(ge=-180, le=180, strict=True)],
    ]

    @field_validator("farmer_coordinates")
    @classmethod
    def check_region(cls, p):
        if not inside(*p):
            raise ValueError("Outside regional bounds")
        return p

    quantity_quintals: float = Field(gt=0, le=1e12, strict=True)
    harvest_date: date | None = None

    @field_validator("harvest_date", mode="before")
    @classmethod
    def iso_date(cls, value):
        if value is None:
            return None
        if (
            not isinstance(value, str)
            or len(value) != 10
            or value[4] != "-"
            or value[7] != "-"
        ):
            raise ValueError("Use YYYY-MM-DD")
        return value

    existing_spoilage_rate: Rate
    daily_spoilage_rate: Rate
    max_storage_days: int = Field(ge=0, le=7, strict=True)
    max_distance_km: float = Field(gt=0, le=1e12, strict=True)
    fixed_transport_charge: Cost = 500
    transport_cost_per_km: Cost = 15
    storage_cost_per_quintal_per_day: Cost = 3
    handling_cost_per_quintal: Cost = 5
    other_costs: Cost = 100
    forecast_steps: Literal[7] = 7


class Demo(Strict):
    mode: Literal["now", "wait", "risk", "empty", "expand"]


def catalog():
    path = Path("market_intelligence/data/combined_mandi_master.csv")
    return read_catalog(path, path.stat().st_mtime_ns)


@lru_cache(2)
def read_catalog(path, modified):
    from market_intelligence.src.agent import SURROUNDING_DISTRICTS

    crops = set()
    districts = set(SURROUNDING_DISTRICTS)
    with path.open(encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            crops.add(r["Commodity"].strip())
            districts.add(r["District"].strip())
    return dict(crops=sorted(crops - {""}), districts=sorted(districts - {""}))


class State(TypedDict, total=False):
    request: dict
    token: str
    user: str | None
    analysis_id: str
    created_at: str
    data: dict
    reliability: dict
    facts: dict
    advisory: dict
    block_order: list[str]
    explanation: str
    source: str
    persistence: str
    steps: list[str]
    error: int
    reason: str
    response: dict


def validate(s):
    try:
        inp = (
            Farmer if s["request"].get("mode", "real") == "real" else Demo
        ).model_validate(s["request"])
        if isinstance(inp, Farmer):
            choices = catalog()
            if inp.crop not in choices["crops"]:
                return dict(error=422, reason="Unsupported crop")
            if inp.farmer_district not in choices["districts"]:
                return dict(error=422, reason="Unsupported district")
        return dict(
            request=inp.model_dump(mode="json"),
            analysis_id=str(uuid.uuid4()),
            created_at=datetime.now(timezone.utc).isoformat(),
        )
    except ValidationError:
        return dict(error=422, reason="Check the farmer input fields.")
    except (OSError, KeyError, csv.Error):
        return dict(error=503, reason="Market dataset unavailable.")


def engine(request):
    run = subprocess.run(
        [sys.executable, "-B", "-m", "backend.worker"],
        input=json.dumps(request),
        text=True,
        capture_output=True,
        timeout=180,
        check=True,
        encoding="utf-8",
        env={**os.environ, "PYTHONIOENCODING": "utf8", "OMP_NUM_THREADS": "1"},
    )
    return json.loads(run.stdout)


def execute(s):
    try:
        return dict(data=engine(s["request"]))
    except subprocess.TimeoutExpired:
        return dict(
            error=504, reason="Market search timed out. Check routing and retry."
        )
    except Exception:
        return dict(
            error=503,
            reason="Analysis unavailable. Check the dataset, models and routing service, then retry.",
        )


def evaluate(s):
    d = s["data"]
    r = d["analytical_result"]
    fs = list(d["forecasts"].values())
    return dict(
        reliability=dict(
            status=r["status"],
            forecast_state=(
                "NOT_REQUESTED"
                if not fs
                else (
                    "ACTIONABLE"
                    if any(f.get("is_actionable") for f in fs)
                    else (
                        "STALE"
                        if any(f.get("data_status") == "STALE" for f in fs)
                        else "UNAVAILABLE_OR_NON_ACTIONABLE"
                    )
                )
            ),
            live_sources=sum(m["data_source"] == "LIVE_API" for m in d["markets"]),
            historical=sum(
                m["data_source"] == "HISTORICAL_FALLBACK" for m in d["markets"]
            ),
            stale=sum(f.get("data_status") == "STALE" for f in fs),
            actionable=sum(bool(f.get("is_actionable")) for f in fs),
            unavailable=sum(not f.get("forecast") for f in fs),
            live_key=None,
            daily_csv=sum(m["data_source"] == "DAILY_CSV" for m in d["markets"]),
        )
    )


def gemini(s):
    try:
        facts = advisory.evidence(s["data"])
        plan = explain.generate(advisory.brief(s["data"], facts))
        if not isinstance(plan, dict):
            return {}
        return compose_result(s, advisory.compose(facts, plan), "Gemini")
    except Exception:
        return {}


def fallback(s):
    try:
        advice = advisory.compose(advisory.evidence(s["data"]))
    except (TypeError, KeyError, ValueError, ArithmeticError):
        advice = {}
    return compose_result(s, advice, "Template")


def compose_result(s, advice, source):
    order = [
        k
        for k in (
            "choice",
            "reason",
            "expenses",
            "comparison",
            "risk",
            "next",
            "warnings",
            "check",
        )
        if k in s["facts"]
    ]
    return dict(
        block_order=order,
        explanation=explain.render(s["facts"], order),
        source=source,
        advisory=advice,
    )


def save(s):
    try:
        history.db(s["token"], history.summary(s), user=s.get("user"))
        return dict(persistence="saved")
    except Exception:
        return dict(persistence="failed")


def finish(s):
    if s.get("error"):
        return {}
    return dict(
        response=dict(
            **s["data"],
            summary={**history.summary(s), "block_order": s["block_order"], "advisory": s["advisory"]},
            persistence=s["persistence"],
            steps=s["steps"] + ["finish"],
        )
    )


def build():
    g = StateGraph(State)

    def node(name, fn):
        def tracked(s):
            return {**fn(s), "steps": s.get("steps", []) + [name]}

        g.add_node(name, tracked)

    node("validate", validate)
    node("integrated_search", execute)
    node("evaluate", evaluate)
    for key in ("recommendation", "no_recommendation"):
        node(
            key, lambda s: dict(facts=explain.context(s["data"], s["request"]["mode"]))
        )
        g.add_conditional_edges(
            key,
            lambda s: (
                "gemini"
                if os.getenv("GEMINI_API_KEY") and os.getenv("GEMINI_MODEL")
                else "fallback"
            ),
            ["gemini", "fallback"],
        )
    node("gemini", gemini)
    node("fallback", fallback)
    node("persist", save)
    node("session_only", lambda s: dict(persistence=s.get("persistence", "disabled")))
    node("finish", finish)
    g.add_edge(START, "validate")
    g.add_conditional_edges(
        "validate",
        lambda s: "finish" if s.get("error") else "integrated_search",
        ["finish", "integrated_search"],
    )
    g.add_conditional_edges(
        "integrated_search",
        lambda s: "finish" if s.get("error") else "evaluate",
        ["finish", "evaluate"],
    )
    g.add_conditional_edges(
        "evaluate",
        lambda s: (
            "recommendation"
            if s["reliability"]["status"] == "SUCCESS"
            else "no_recommendation"
        ),
        ["recommendation", "no_recommendation"],
    )

    def target(s):
        return "persist" if history.enabled() else "session_only"

    g.add_conditional_edges(
        "gemini",
        lambda s: target(s) if s.get("explanation") else "fallback",
        ["fallback", "persist", "session_only"],
    )
    g.add_conditional_edges("fallback", target, ["persist", "session_only"])
    g.add_conditional_edges(
        "persist",
        lambda s: "finish" if s["persistence"] == "saved" else "session_only",
        ["finish", "session_only"],
    )
    g.add_edge("session_only", "finish")
    g.add_edge("finish", END)
    return g.compile()


workflow = build()
