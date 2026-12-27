"""New design, version 2: the comparing code with one kind of gap closed.

Version 1 stays frozen in try2/claims.py. The AI sees exactly the same
instructions and form as before. Only the comparing changes.

The rule: a claim that could never clash with the bank's check tells us nothing,
so it counts as "not said". That covers:
- time at the address "more than 0 months", or "less than" a whole lifetime
- a moving date in the future
- "away from home" without saying which country
"""

import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "try2"))

from claims import NOT_SAID, check_form, compare, form_for, read_date, topic_of  # noqa: E402,F401  Frozen version 1.

LIFETIME = 1200  # Months in 100 years.


def says_nothing(form, topic, reply_date):
    """True if the claim fits every possible check result, or makes no sense."""
    if topic == "address":
        if form["how_said"] == "a date":
            year, month = read_date(form["moved_in"])
            today = date.fromisoformat(reply_date)
            return (year, month or 1) > (today.year, today.month)
        if form["how_said"] == "a length of time":
            months, kind = form["length_months"], form["length_kind"]
            return months < 0 or (kind == "more than" and months < 1) or (kind == "less than" and not 0 < months < LIFETIME)
    if topic == "location":
        return form["sent_from"] == "away from home"
    return False


def compare2(form, topic, checks, reply_date):
    if says_nothing(form, topic, reply_date):
        return "can't check", "the claim tells us nothing about what the bank asked"
    return compare(form, topic, checks, reply_date)
