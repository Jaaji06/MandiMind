"""Constrained generation. Every factual sentence is bound to the engine output."""

import json
import os


def money(x):
    if x is None:
        return "unavailable"
    whole, decimal = f"{abs(x):.2f}".split(".")
    groups = [whole[-3:]]
    whole = whole[:-3]
    while whole:
        groups.insert(0, whole[-2:])
        whole = whole[:-2]
    return ("-" if x < 0 else "") + "₹" + ",".join(groups) + "." + decimal


def context(data, mode="real"):
    r = data["analytical_result"]
    b = r.get("best_selling_option")
    facts = {
        "reason": r["explanation"],
        "check": "Before travelling, confirm the day’s price, opening hours and transport charge with the mandi.",
    }
    if mode != "real":
        facts["reason"] = "Simulated presentation example. " + facts["reason"]
    if b:
        a = r.get("best_lower_risk_option")
        parts = data["breakdown"].get(b["mandi_name"] + b["selling_date"], {})
        facts.update(
            choice=f"{r['decision'].replace('_', ' ').capitalize()} at {b['mandi_name']} on {b['selling_date']}. Estimated net proceeds are {money(b['net_profit'])} ({b['data_source']}).",
            expenses=f"Transport ({money(parts.get('transport_cost'))}) and storage ({money(parts.get('storage_cost'))}) reduce proceeds. After spoilage, revenue is based on {b['saleable_quantity']:.3f} quintals.",
            comparison=f"Change in expected profit from waiting: {money(r.get('benefit_of_waiting'))}.",
            risk=f"Overall risk: {(b.get('risk_assessment') or {}).get('overall_risk', 'UNKNOWN')}. "
            + (
                f"Lower-risk option: {a['mandi_name']} on {a['selling_date']}, profit trade-off {money(r.get('profit_tradeoff_for_lower_risk'))}."
                if a
                else "No lower-risk alternative was reported."
            ),
        )
    elif r["status"] == "NO_PROFITABLE_SELLING_OPTIONS":
        facts["next"] = "Review your costs and prices before making a sale."
    else:
        facts["next"] = (
            "Check excluded markets below. A verified route within range and either a reliable same-day price or an eligible forecast date are needed. Historical prices alone cannot support travel."
        )
    facts["warnings"] = (
        " ".join(r.get("warnings", [])) or "Expected profit is uncertain."
    )
    if mode != "real" and b:
        facts["choice"] = facts["choice"].replace("(LIVE_API)", "(Simulated)")
    return facts


def generate(brief):
    from google import genai
    from google.genai import types

    with genai.Client(
        api_key=os.environ["GEMINI_API_KEY"],
        http_options=types.HttpOptions(
            timeout=12000, retry_options=types.HttpRetryOptions(attempts=1)
        ),
    ) as client:
        out = client.models.generate_content(
            model=os.environ["GEMINI_MODEL"],
            contents=json.dumps(brief),
            config=types.GenerateContentConfig(
                system_instruction=(
                    "Help a Karnataka farmer understand a fixed mandi decision. Choose one or two distinct "
                    "focus topics from the supplied topics, preferring waiting or today and alternative "
                    "over choice when available. The app fills in verified prices and dates. "
                    "Return JSON containing only focus."
                ),
                response_mime_type="application/json",
                response_schema=types.Schema(type="OBJECT",properties={
                    "focus":types.Schema(type="ARRAY",items=types.Schema(type="STRING",enum=brief["topics"])),
                    }, required=["focus"]),
            ),
        )
        return json.loads(out.text)


def render(facts, order):
    if (
        not isinstance(order, list)
        or sorted(order) != sorted(facts)
        or order[0] != ("choice" if "choice" in facts else "reason")
        or order[-1] != "check"
    ):
        raise ValueError("Invalid explanation")
    return " ".join(facts[key] for key in order)
