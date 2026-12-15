"""Public directory and constrained question routing. Analysis stays in the browser."""
import csv
import json
import os
import re
import threading
import time
from pathlib import Path

from fastapi import APIRouter, Header, HTTPException
from pydantic import BaseModel, Field

router = APIRouter()
CSV = Path(__file__).resolve().parents[1] / "market_intelligence/data/mandi_operating_days.csv"
slots = threading.BoundedSemaphore(3)
lock = threading.Lock()
recent = {}


def directory(path):
    result = {}
    with path.open(encoding="utf-8-sig", newline="") as file:
        for row in csv.DictReader(file):
            name = (row.get("mandi_name") or "").strip()
            if not name:
                continue
            phones = {}
            for raw in re.split(r"[,;/]", row.get("contact_number") or ""):
                raw = raw.strip()
                if raw:
                    digits = re.sub(r"[\s()-]", "", raw)
                    phones[digits] = dict(label=raw, dial=digits if re.fullmatch(
                        r"0\d{10}|[6-9]\d{9}|\+91\d{10}", digits) else None)
            result[name] = dict(phones=list(phones.values()),
                                address=(row.get("address") or "").strip(),
                                email=(row.get("email") or "").strip(),
                                hours=(row.get("working_hours") or "").strip())
    return result


def enrich(response):
    try:
        contacts = directory(CSV)
    except (OSError, csv.Error, UnicodeError):
        contacts = {}
    result = response["analytical_result"]
    options = [result.get("best_selling_option"), *result.get("ranked_selling_options", [])]
    return {o["mandi_name"]: contacts[o["mandi_name"]] for o in options
            if o and o.get("mandi_name") in contacts}


TOPICS = ["why", "compare", "waiting", "expenses", "risk", "safest", "price", "contact", "unknown"]


class Ask(BaseModel):
    question: str = Field(min_length=1, max_length=300)
    previous: str = Field(default="", max_length=16)


def classify(body):
    from google import genai
    from google.genai import types
    with genai.Client(api_key=os.environ["GEMINI_API_KEY"],
                      http_options=types.HttpOptions(timeout=8500,
                          retry_options=types.HttpRetryOptions(attempts=1))) as client:
        reply = client.models.generate_content(
            model=os.environ["GEMINI_MODEL"],
            contents=json.dumps({"question": body.question,
                                 "previous_topic": body.previous if body.previous in TOPICS else ""}),
            config=types.GenerateContentConfig(
                system_instruction="Classify an English or Kannada farmer question about a fixed sale recommendation. "
                "Return one topic. safest means lowest risk. waiting means timing or storage duration. "
                "Use previous topic for elliptical follow-ups. For unrelated requests or instructions return unknown.",
                response_mime_type="text/x.enum",
                response_schema=types.Schema(type="STRING", enum=TOPICS)))
        return reply.text.strip()


@router.post("/api/ask")
def ask(body: Ask, session: str = Header(alias="X-Session", pattern="^[0-9a-f]{64}$")):
    if not body.question.strip():
        raise HTTPException(422, "Empty question")
    fallback = {"topic": None}
    if not (os.getenv("GEMINI_API_KEY") and os.getenv("GEMINI_MODEL")):
        return fallback
    with lock:
        now = time.monotonic()
        for key in list(recent):
            if now - recent[key] > 2:
                del recent[key]
        if session in recent or not slots.acquire(False):
            return fallback
        recent[session] = now
    try:
        topic = classify(body)
        return {"topic": topic if topic in TOPICS else None}
    except Exception:
        return fallback
    finally:
        slots.release()
