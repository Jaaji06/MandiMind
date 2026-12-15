"""Local fact rendering with Gemini-selected priorities."""
from decimal import Decimal
from .explain import money


def evidence(data):
    r = data["analytical_result"]
    b = r.get("best_selling_option")
    facts = {}

    def add(topic, en, kn):
        facts[topic] = {"en":en, "kn":kn}

    if not b:
        if r["status"] == "NO_PROFITABLE_SELLING_OPTIONS":
            add("costs", "None of the evaluated options covers all entered costs. Check the vehicle charge before trying again.",
                "ಪರಿಶೀಲಿಸಿದ ಆಯ್ಕೆಗಳಲ್ಲಿ ನಮೂದಿಸಿದ ಎಲ್ಲ ವೆಚ್ಚಗಳನ್ನು ಭರಿಸುವಷ್ಟು ಆದಾಯವಿಲ್ಲ. ವಾಹನದ ಬಾಡಿಗೆ ಪರಿಶೀಲಿಸಿ.")
        else:
            add("eligibility", "No market passed all checks. Review the exclusions before planning a trip.",
                "ಎಲ್ಲ ಷರತ್ತುಗಳನ್ನು ಪೂರೈಸಿದ ಮಾರುಕಟ್ಟೆ ಇಲ್ಲ. ಪ್ರಯಾಣಕ್ಕೂ ಮುನ್ನ ಆಯ್ಕೆಗಳನ್ನು ಕೈಬಿಟ್ಟ ಕಾರಣ ಪರಿಶೀಲಿಸಿ.")
        return facts
    name, day = b["mandi_name"], b["selling_date"]
    net = money(b["net_profit"])
    add("choice", f"{name} on {day} ranks first on estimated net return: {net} after the costs entered.",
        f"{day} ರಂದು {name} ಮೊದಲ ಸ್ಥಾನದಲ್ಲಿದೆ. ನಮೂದಿಸಿದ ವೆಚ್ಚಗಳನ್ನು ಕಳೆದ ನಂತರ ಅಂದಾಜು ನಿವ್ವಳ ಆದಾಯ {net}.")
    diff = r.get("benefit_of_waiting")
    if diff is not None:
        gap = money(abs(diff))
        if diff > 0:
            add("waiting", f"The best future option could return {gap} more than the best sale today, after costs and spoilage.",
                f"ವೆಚ್ಚ ಮತ್ತು ನಷ್ಟ ಕಳೆದ ಬಳಿಕ ಇಂದಿನ ಅತ್ಯುತ್ತಮ ಆಯ್ಕೆಗಿಂತ ಮುಂದಿನ ದಿನದ ಆಯ್ಕೆಯಲ್ಲಿ {gap} ಹೆಚ್ಚು ಸಿಗಬಹುದು.")
        elif diff < 0:
            add("today", f"Today's best sale could return {gap} more than the best later option.",
                f"ಮುಂದಿನ ದಿನದ ಅತ್ಯುತ್ತಮ ಆಯ್ಕೆಗಿಂತ ಇಂದು ಮಾರಿದರೆ {gap} ಹೆಚ್ಚು ಸಿಗಬಹುದು.")
        else:
            add("tie","The best immediate and later returns are equal.","ಇಂದು ಮತ್ತು ಮುಂದಿನ ದಿನದ ಅತ್ಯುತ್ತಮ ನಿವ್ವಳ ಆದಾಯ ಸಮಾನವಾಗಿದೆ.")
    elif b.get("storage_days",0)>0:
        add("no_today","There is no eligible sale today to compare against. Waiting has no confirmed advantage over today's price.",
            "ಇಂದಿನ ಮಾರಾಟಕ್ಕೆ ಅರ್ಹ ಆಯ್ಕೆ ಇಲ್ಲ. ಕಾಯುವುದರಿಂದ ಹೆಚ್ಚು ಸಿಗುತ್ತದೆ ಎಂದು ಖಚಿತವಾಗಿ ಹೇಳಲಾಗುವುದಿಲ್ಲ.")
    other = next((v for v in r.get("ranked_selling_options",[])
                  if v["mandi_name"] != name),None)
    if other:
        delta = Decimal(str(b["net_profit"])) - Decimal(str(other["net_profit"]))
        alt = other["mandi_name"]+" ("+other["selling_date"]+")"
        if delta > 0:
            gap = money(float(delta))
            add("alternative", f"The estimated net return is {gap} higher than at {alt}.",
                f"{alt} ಆಯ್ಕೆಗಿಂತ ಅಂದಾಜು ನಿವ್ವಳ ಆದಾಯ {gap} ಹೆಚ್ಚು.")
            if (other["selling_price_per_quintal"] > b["selling_price_per_quintal"]
                    and other["total_expenses"] > b["total_expenses"]):
                add("higher_quote", f"{alt} offers a higher price per quintal but also has higher expenses. Its estimated net return is {gap} lower.",
                    f"{alt} ನಲ್ಲಿ ಪ್ರತಿ ಕ್ವಿಂಟಾಲ್ ದರ ಹೆಚ್ಚಿದ್ದರೂ ವೆಚ್ಚವೂ ಹೆಚ್ಚು. ಅಂದಾಜು ನಿವ್ವಳ ಆದಾಯ {gap} ಕಡಿಮೆ.")
        elif delta == 0:
            add("alternative",f"{alt} has the same estimated net return.",f"{alt} ನಲ್ಲಿಯೂ ಅಂದಾಜು ನಿವ್ವಳ ಆದಾಯ ಸಮಾನವಾಗಿದೆ.")
    parts = data.get("breakdown",{}).get(name+day,{})
    if parts.get("transport_cost") is not None and parts.get("storage_cost") is not None:
        travel, storage = money(parts["transport_cost"]), money(parts["storage_cost"])
        add("expenses", f"The estimate includes {travel} for transport and {storage} for storage.",
            f"ಅಂದಾಜಿನಲ್ಲಿ ಸಾರಿಗೆಗೆ {travel} ಮತ್ತು ಸಂಗ್ರಹಣೆಗೆ {storage} ಸೇರಿವೆ.")
    lower = r.get("best_lower_risk_option")
    if lower and r.get("profit_tradeoff_for_lower_risk") is not None:
        alt = lower["mandi_name"]+" ("+lower["selling_date"]+")"
        gap = money(r["profit_tradeoff_for_lower_risk"])
        add("lower_risk",f"{alt} has lower assessed risk. The estimated return you give up is {gap}.",
            f"{alt} ಆಯ್ಕೆಯಲ್ಲಿ ಅಂದಾಜು ಅಪಾಯ ಕಡಿಮೆ. ನಿವ್ವಳ ಆದಾಯದ ವ್ಯತ್ಯಾಸ {gap}.")
    if b.get("data_source")=="FORECAST":
        add("forecast","The selling price is a forecast. Confirm the rate before arranging transport.",
            "ಮಾರಾಟದ ದರ ಮುನ್ಸೂಚನೆಯಾಗಿದೆ. ವಾಹನ ವ್ಯವಸ್ಥೆ ಮಾಡುವ ಮೊದಲು ದರ ಖಚಿತಪಡಿಸಿ.")
    return facts


def brief(data, facts):
    """No names, dates, amounts, location, profile, history or free user input."""
    r = data["analytical_result"]
    b = r.get("best_selling_option") or {}
    risk = (b.get("risk_assessment") or {}).get("overall_risk")
    return dict(topics=list(facts), risk=risk if risk in ("HIGH","MEDIUM","LOW") else "UNKNOWN",
                forecast=b.get("data_source")=="FORECAST", has_storage=bool(b.get("storage_days")),
                higher_expenses_at_alternative="higher_quote" in facts)


def compose(facts, plan=None):
    topics = list(facts)
    if plan is not None:
        if not isinstance(plan,dict) or set(plan)!={"focus"}:
            raise ValueError("Invalid plan")
        focus = plan["focus"]
        if not isinstance(focus,list) or not 1<=len(focus)<=2 or len(set(focus))!=len(focus) or any(k not in facts for k in focus):
            raise ValueError("Invalid focus")
        topics = focus + topics
    required = [k for k in ("choice","no_today","higher_quote","lower_risk") if k in facts]
    chosen = list(dict.fromkeys(required+topics))
    if "higher_quote" in chosen and "alternative" in chosen:
        chosen.remove("alternative")
    chosen = chosen[:max(len(required),4)]
    return {lang:dict(lines=[facts[k][lang] for k in chosen]) for lang in ("en","kn")}
