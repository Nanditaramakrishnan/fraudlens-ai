"""New design: the AI writes down the claim, then plain code compares it.

1. topic_of(question) works out what the bank asked about.
2. The AI fills in the small fixed form for that topic: form_for(topic).
3. compare(form, topic, checks, reply_date) returns (label, why).

It only looks at the claim that answers the bank's question. Side remarks about
other things are ignored.
"""

from datetime import date

from keyword_rules import CANT_CHECK, CONTRADICTS, MATCHES, normalise, question_topics

NOT_SAID = "not said"
JOBS = ["employed", "self-employed", "unemployed", "student", "retired"]


def one_of(*values):
    return {"type": "string", "enum": [*values, NOT_SAID]}


# The boxes for each topic. The AI only gets the boxes for the bank's question.
BOXES = {
    "address": {
        "how_said": one_of("a date", "a length of time"),
        "moved_in": {"type": "string"},
        "length_kind": one_of("about", "more than", "less than"),
        "length_months": {"type": "number"},
    },
    "job": {"job": one_of(*JOBS)},
    "phone": {"phone_working": one_of("yes", "no")},
    "email": {"email_has_name": one_of("yes", "no")},
    "location": {"sent_from": one_of("home", "another country", "away from home")},
    "device": {"other_applications": one_of(*[str(n) for n in range(21)], "some")},
}


def topic_of(question):
    """What the bank's question is about, or None."""
    topics = question_topics(normalise(question))
    return next(iter(topics)) if len(topics) == 1 else None


def form_for(topic):
    boxes = {"claim": {"type": "string"}, **BOXES[topic]}
    return {"type": "object", "properties": boxes, "required": list(boxes)}


def check_form(form, topic):
    """Raise ValueError if the form is not filled in properly."""
    rules = form_for(topic)["properties"]
    if not isinstance(form, dict) or set(form) != set(rules):
        raise ValueError("boxes missing")
    for name, rule in rules.items():
        if "enum" in rule and form[name] not in rule["enum"]:
            raise ValueError(f"{name} is not one of the choices")
    if topic == "address":
        if isinstance(form["length_months"], bool) or not isinstance(form["length_months"], (int, float)):
            raise ValueError("length_months is not a number")
        if form["how_said"] == "a date":
            read_date(form["moved_in"])


def read_date(text):
    """Turn "2024-09" into (2024, 9) and "2024" into (2024, None)."""
    parts = [int(x) for x in text.split("-")]
    month = parts[1] if len(parts) > 1 else None
    if len(parts) > 3 or not 1900 <= parts[0] <= 2100 or not (month is None or 1 <= month <= 12):
        raise ValueError("moved_in is not a date")
    return parts[0], month


def address_agrees(form, months, today):
    """True, False or None (nothing said) for the time at the address."""
    if form["how_said"] == "a date":
        year, month = read_date(form["moved_in"])
        if month is None:  # Only a year, so allow the whole year.
            newest = (today.year - year) * 12 + today.month - 12
            return newest - 1 <= months <= newest + 12
        claimed = (today.year - year) * 12 + today.month - month
        return abs(claimed - months) <= max(1.5, months * 0.1)
    if form["how_said"] == "a length of time":
        claimed, kind = form["length_months"], form["length_kind"]
        if kind == "about":
            return abs(claimed - months) <= max(1, claimed * 0.25)
        if kind == "more than":
            return months >= claimed * 0.95
        if kind == "less than":
            return months <= claimed
    return None


def compare(form, topic, checks, reply_date):
    """Compare one claim with one bank check. Returns the label and the reason."""
    agrees = None
    abroad = checks["from_another_country"] == "yes"
    others = int(checks["other_apps_same_device_last_2_months"])
    if topic == "address":
        agrees = address_agrees(form, float(checks["months_at_address"]), date.fromisoformat(reply_date))
    elif topic == "job" and form["job"] != NOT_SAID:
        agrees = form["job"] == checks["job_status"]
    elif topic == "phone" and form["phone_working"] != NOT_SAID:
        agrees = form["phone_working"] == checks["phone_valid"]
    elif topic == "email" and form["email_has_name"] != NOT_SAID:
        agrees = form["email_has_name"] == checks["email_matches_name"]
    elif topic == "location":
        if form["sent_from"] == "home":  # Every home address is in the bank's country.
            agrees = not abroad
        elif form["sent_from"] == "another country":
            agrees = abroad
        elif form["sent_from"] == "away from home" and abroad:
            agrees = True  # Fits, but it could never clash.
    elif topic == "device":
        if form["other_applications"] == "some":
            agrees = others > 0
        elif form["other_applications"] != NOT_SAID:
            agrees = int(form["other_applications"]) == others
    if agrees is None:
        return CANT_CHECK, "no clear claim about what the bank asked"
    if agrees:
        return MATCHES, f"the claim fits the {topic} check"
    return CONTRADICTS, f"the claim clashes with the {topic} check"
