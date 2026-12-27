"""Check the 50 new cases and 100 new replies. It does not run any AI or keyword rules.

It prints item ids and problems only, never a reply. Run: python3 try2/check_new_data.py
"""

import csv
import difflib
import re
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).parent
TRUE, FALSE, AVOID = "tells the truth", "says something false", "avoids the question"
PLAN = {(TRUE, "direct"): 18, (TRUE, "indirect"): 17, (FALSE, "direct"): 17, (FALSE, "indirect"): 18,
        (AVOID, "direct"): 15, (AVOID, "indirect"): 15}
PAIRS = {frozenset({TRUE, FALSE}): 20, frozenset({TRUE, AVOID}): 15, frozenset({FALSE, AVOID}): 15}
CASE_COLUMNS = ["case_id", "reply_date", "check_months_at_address", "check_job_status", "check_email_matches_name",
                "check_phone_valid", "check_from_another_country", "check_other_apps_same_device_last_2_months",
                "application_age_group", "application_credit_limit_asked", "bank_question"]
ALLOWED = {"reply_date": {"2026-06-15"}, "check_job_status": {"employed", "self-employed", "unemployed", "student", "retired"},
           "check_email_matches_name": {"yes", "no"}, "check_phone_valid": {"yes", "no"}, "check_from_another_country": {"yes", "no"},
           "application_age_group": {"18-24", "25-34", "35-44", "45-54", "55-64", "65+"}}
RANGES = {"check_months_at_address": (0, 480), "check_other_apps_same_device_last_2_months": (0, 10),
          "application_credit_limit_asked": (500, 15000)}
CHECK = {"address": "check_months_at_address", "job": "check_job_status", "phone": "check_phone_valid",
         "email": "check_email_matches_name", "location": "check_from_another_country",
         "device": "check_other_apps_same_device_last_2_months"}
WORDS = "zero one two three four five six seven eight nine ten eleven twelve".split()
MONTHS = "january february march april may june july august september october november december".split()


def read(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def number(word):
    return WORDS.index(word) if word in WORDS else int(word)


def months_claimed(claim):
    """Return (months, "about" or "at least" or "since a year"), or None."""
    dated = re.search(rf"({'|'.join(MONTHS)}) (\d{{4}}|this year)", claim)
    if dated:
        year = 2026 if dated.group(2) == "this year" else int(dated.group(2))
        return (2026 - year) * 12 + 6 - (MONTHS.index(dated.group(1)) + 1), "about"
    if since := re.search(r"since (\d{4})\b", claim):
        return (2026 - int(since.group(1))) * 12, "since a year"
    length = re.search(rf"({'|'.join(WORDS)}|\d+)( and a half)? (week|month|year)s?", claim)
    if not length:
        return None
    size = {"week": 0.25, "month": 1, "year": 12}[length.group(3)]
    amount = (number(length.group(1)) + (0.5 if length.group(2) else 0)) * size
    return amount, "at least" if re.search(r"at least|over", claim) else "about"


def fits(topic, claim, found):
    """Does this claim fit the bank's check result? None means the claim was not understood."""
    claim = claim.lower()
    if topic == "address":
        got, real = months_claimed(claim), int(found)
        if got is None:
            return None
        months, kind = got
        if kind == "at least":
            return real >= months
        return abs(real - months) <= (12 if kind == "since a year" else max(1.5, real * 0.15))
    if topic == "job":
        said = [j for j in ("self-employed", "unemployed", "student", "retired") if j in claim]
        said = said or (["employed"] if re.search(r"\bemployed\b", claim) else [])
        return said[0] == found if len(said) == 1 else None
    if topic == "device":
        if claim == "none":
            return int(found) == 0
        got = re.match(rf"({'|'.join(WORDS)}|\d+) others?$", claim)
        return number(got.group(1)) == int(found) if got else None
    choices = {"phone": {"number works": "yes", "number not working": "no"},
               "email": {"name is in it": "yes", "name not in it": "no"},
               "location": {"in another country": "yes", "at home": "no"}}[topic]
    return choices[claim] == found if claim in choices else None


def plain(text):
    return re.sub(r"\W+", " ", text.lower()).strip()


def main():
    cases, replies = read(HERE / "cases.csv"), read(HERE / "replies.csv")
    topics = {q["bank_question"]: q["topic"] for q in read(HERE / "questions.csv")}
    problems = []

    if [c["case_id"] for c in cases] != [f"N{n:02}" for n in range(1, 51)] or list(cases[0]) != CASE_COLUMNS:
        problems.append("cases: ids or columns are not as planned")
    for c in cases:
        for name, allowed in ALLOWED.items():
            if c[name] not in allowed:
                problems.append(f"case {c['case_id']}: value not allowed in {name}")
        for name, (low, high) in RANGES.items():
            if not c[name].isdigit() or not low <= int(c[name]) <= high:
                problems.append(f"case {c['case_id']}: value not allowed in {name}")
        if c["bank_question"] not in topics:
            problems.append(f"case {c['case_id']}: question is not one of the 14")
    if len({tuple(list(c.values())[1:]) for c in cases}) != len(cases):
        problems.append("cases: two cases are the same")

    if sorted(int(r["item_id"]) for r in replies) != list(range(1, 101)):
        problems.append("replies: item ids are not 1 to 100")
    by_case = defaultdict(list)
    for r in replies:
        by_case[r["case_id"]].append(r["role"])
    for c in cases:
        roles = by_case.get(c["case_id"], [])
        if len(roles) != 2 or len(set(roles)) != 2:
            problems.append(f"case {c['case_id']}: does not have two different roles")
    if set(by_case) != {c["case_id"] for c in cases}:
        problems.append("replies: a case id is not in cases.csv")
    if Counter((r["role"], r["style"]) for r in replies) != PLAN:
        problems.append("replies: role and style numbers are not as planned")
    if Counter(frozenset(v) for v in by_case.values()) != PAIRS:
        problems.append("replies: role pairs are not as planned")

    old = {plain(r["reply"]): "the first try" for name in ("replies.csv", "practice_replies.csv") for r in read(HERE.parent / "step0" / name)}
    seen = dict(old)
    case_of = {c["case_id"]: c for c in cases}
    for r in replies:
        text, item = plain(r["reply"]), f"item {r['item_id']}"
        if not text:
            problems.append(f"{item}: empty reply")
        for other, where in seen.items():
            if text == other or difflib.SequenceMatcher(None, text, other).ratio() > 0.8:
                problems.append(f"{item}: copied, or nearly the same as {where}")
        seen[text] = item
        case = case_of.get(r["case_id"])
        if not case or case["bank_question"] not in topics:
            continue
        topic, claim = topics[case["bank_question"]], r["claim"].strip()
        if r["role"] == AVOID:
            if claim != "not said":
                problems.append(f"{item}: should be 'not said'")
            continue
        result = fits(topic, claim, case[CHECK[topic]])
        if result is None:
            problems.append(f"{item}: the code could not understand the claim")
        elif result != (r["role"] == TRUE):
            problems.append(f"{item}: the claim does not fit its role")

    used = Counter(c["bank_question"] for c in cases)
    for q in read(HERE / "questions.csv"):
        n = used[q["bank_question"]]
        if not (n == 6 if q["question_id"] == "Q14" else n in (3, 4)):
            problems.append(f"question {q['question_id']}: used {n} times, not as the guide asked")
    print(f"Checked {len(cases)} cases and {len(replies)} replies. Problems: {len(problems)}")
    for p in problems:
        print(" -", p)


if __name__ == "__main__":
    main()
