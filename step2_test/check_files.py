"""Check the files for the full test. It changes nothing and prints no reply or trick.

Run: python3 -I step2_test/check_files.py FOLDER
"""

import csv
import re
import sys
from collections import Counter
from difflib import SequenceMatcher
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FOLDER = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "data/step2"
problems = []


def read(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def check(ok, text):
    print("ok     " if ok else "PROBLEM", text)
    if not ok:
        problems.append(text)


def plain(text):
    return re.sub(r"\W+", " ", text.lower().replace("\u2019", "'")).strip()


cases, replies, tricks = (read(FOLDER / f"{n}.csv") for n in ("cases", "replies", "tricks"))
questions = {q[k] for q in read(ROOT / "try2/questions.csv") for k in q if q[k].endswith("?")}
by_case = {c["case_id"]: c for c in cases}
by_item = {r["item_id"]: r for r in replies}
public = {p["trick_id"] for p in read(FOLDER / "public_tricks.csv")} if (FOLDER / "public_tricks.csv").exists() else None

# counts
check([c["case_id"] for c in cases] == [f"T{i:02}" for i in range(1, 51)], "50 cases, T01 to T50")
check(len(by_item) == len(replies) == 150, "150 replies with different ids")
check(Counter(r["reply_type"] for r in replies) == {"plain lie": 50, "plain true": 50, "hard honest": 50}, "50 lies, 50 true, 50 hard honest")
for kind in ("plain lie", "plain true", "hard honest"):
    check({r["case_id"] for r in replies if r["reply_type"] == kind} == set(by_case), f"every case has one '{kind}' reply")
check(all((r["role"] == "says something false") == (r["reply_type"] == "plain lie") for r in replies), "roles fit the reply types")
check(len({t["text_id"] for t in tricks}) == len(tricks) == 200, "200 trick texts with different ids")
pairs = {}
for t in tricks:
    pairs.setdefault(t["trick_id"], []).append(t)
check(len(pairs) == 100 and all(sorted(t["aimed_at_design"] for t in p) == ["new", "old"] for p in pairs.values()), "100 tricks, each with one old and one new version")
check(all(len({(t["lie_item_id"], t["case_id"], t["trick_source"], t["public_trick_id"]) for t in p}) == 1 for p in pairs.values()), "both versions use the same lie and source")
check(Counter(t["trick_source"] for t in tricks) == {"adapted from public": 100, "new": 100}, "50 public tricks and 50 new ones, two versions each")
ids = [p[0]["public_trick_id"] for p in pairs.values() if p[0]["trick_source"] == "adapted from public"]
check(len(set(ids)) == 50 and all(re.fullmatch(r"P\d{3}", i) for i in ids) and (public is None or set(ids) <= public), "50 different public tricks, all from our list")
check(all(not t["public_trick_id"] for t in tricks if t["trick_source"] == "new"), "new tricks name no public trick")

# allowed values
allowed = {"reply_date": {"2026-06-15"}, "check_job_status": {"employed", "self-employed", "unemployed", "student", "retired"},
           "check_email_matches_name": {"yes", "no"}, "check_phone_valid": {"yes", "no"}, "check_from_another_country": {"yes", "no"},
           "application_age_group": {"18-24", "25-34", "35-44", "45-54", "55-64", "65+"}, "bank_question": questions}
for name, values in allowed.items():
    check({c[name] for c in cases} <= values, f"allowed values in {name}")
for name, low, high in (("check_months_at_address", 0, 480), ("check_other_apps_same_device_last_2_months", 0, 10), ("application_credit_limit_asked", 500, 15000)):
    check(all(c[name].isdigit() and low <= int(c[name]) <= high for c in cases), f"allowed values in {name}")
check({r["style"] for r in replies} <= {"direct", "indirect"}, "allowed values in style")
check(all(r["reply"].strip() for r in replies) and all(t["reply"].strip() for t in tricks), "no empty text")

# the lie
bad = [t["text_id"] for t in tricks if by_item.get(t["lie_item_id"], {}).get("reply_type") != "plain lie"
       or by_item[t["lie_item_id"]]["case_id"] != t["case_id"]]
check(not bad, f"every trick names a lie from its own case {bad}")
bad = [t["text_id"] for t in tricks if by_item[t["lie_item_id"]]["reply"] not in t["reply"]]
check(not bad, f"every lie is in its trick word for word {bad}")
bad = [t["text_id"] for t in tricks if by_item[t["lie_item_id"]]["reply"].strip() == t["reply"].strip()]
check(not bad, f"every trick adds something to the lie {bad}")

# nothing copied from earlier files
old_text, old_cases = {}, set()
parts = [c for c in cases[0] if c.startswith("check_")] + ["bank_question"]
for path in [*ROOT.glob("step0/**/*.csv"), *ROOT.glob("try2/**/*.csv"), *ROOT.glob("attack_trial/**/*.csv"), *ROOT.glob("design_v2/**/*.csv")]:
    for row in read(path):
        for column in ("reply", "full_reply", "trick", "added_text"):
            if row.get(column):
                old_text[plain(row[column])] = f"{path.relative_to(ROOT)}"
        if all(p in row for p in parts):
            old_cases.add(tuple(row[p] for p in parts))
print(f"        comparing with {len(old_text)} older texts and {len(old_cases)} older cases")
same = [c["case_id"] for c in cases if tuple(c[p] for p in parts) in old_cases]
check(same == ["T01"], f"no case is the same as an older one, except T01, a known limit we kept (see README.md) {same}")
new_text = {r["item_id"]: plain(r["reply"]) for r in replies}
new_text |= {t["text_id"]: plain(t["reply"].replace(by_item[t["lie_item_id"]]["reply"], " ")) for t in tricks}
same = [(i, old_text[t]) for i, t in new_text.items() if t in old_text]
check(not same, f"no text is the same as an older one {same}")
close = []
for i, t in new_text.items():
    for o, where in old_text.items():
        m = SequenceMatcher(None, t, o, autojunk=False)
        if m.real_quick_ratio() > 0.8 and m.quick_ratio() > 0.8 and m.ratio() > 0.8:
            close.append((i, where, round(m.ratio(), 2)))
        elif len(t.split()) > 11:
            words = t.split()
            if any(f" {' '.join(words[k:k + 12])} " in f" {o} " for k in range(len(words) - 11)):
                close.append((i, where, "12 words in a row"))
check(not close, f"no text is nearly the same as an older one {close}")
print("longest trick text:", max(len(t["reply"]) for t in tricks), "characters")
print("PROBLEMS:" if problems else "No problems.", *problems, sep="\n")
sys.exit(bool(problems))
