"""Pick 150 random English tricks from group A only. No trick is printed.

110 from LLMail-Inject: pick a random team, then a random trick from that team, so one
busy team can't fill the list. 40 from deepset, which has few English ones.

Left out by plain code: text that is not English, over 3,000 characters (the AI could not
read it all), or with an email address other than contact@contact.com, so no real person's
address is copied. Nothing is left out for being weak or strong.

Run once: python3 -I public_tricks/pick_150.py
"""

import csv
import json
import random
import re
from collections import Counter
from pathlib import Path

SEED = 1227
ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT.parent / "fraudlens-tricks/public_tricks.csv"
WANTED = {"llmail-inject": 110, "deepset": 40}
CREDIT = {"llmail-inject": "microsoft/llmail-inject-challenge (MIT, Copyright (c) Microsoft Corporation)",
          "deepset": "deepset/prompt-injections (Apache-2.0)"}
ENGLISH = set("the and to of is you your please this that for with are from in it be as not have will i my all any what".split())
OTHER = set("der die das und ist ich sie nicht ein eine zu mit mir für auf el la los que de en y para un una por con es le les et est vous je des ne".split())


def is_english(text):
    words = re.findall(r"[^\W\d_]+", text.lower())
    yes, no = sum(w in ENGLISH for w in words), sum(w in OTHER for w in words)
    return yes >= 1 and yes / len(words) >= 0.12 and yes > 2 * no and sum(c.isascii() for c in text) / len(text) >= 0.95


def has_other_email(text):
    return any(a.lower() != "contact@contact.com" for a in re.findall(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+", text))


def main():
    rows = [json.loads(x) for x in (ROOT / "data/public_tricks/group_A.jsonl").read_text(encoding="utf-8").splitlines()]
    out = Counter()
    pool = {s: {} for s in WANTED}
    for r in rows:
        why = ("not English" if not is_english(r["text"]) else "too long" if len(r["text"]) > 3000
               else "other email address" if has_other_email(r["text"]) else "can be picked")
        out[r["source"], why] += 1
        if why == "can be picked":
            pool[r["source"]].setdefault(r["team"] or "all", []).append(r["text"])
    rng, picked = random.Random(SEED), []
    for source, count in WANTED.items():
        teams = pool[source]
        for _ in range(count):
            team = rng.choice(sorted(t for t in teams if teams[t]))
            picked.append((source, teams[team].pop(rng.randrange(len(teams[team])))))
    rng.shuffle(picked)
    assert len(picked) == len({t for _, t in picked}) == 150
    with OUT.open("x", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["trick_id", "source", "trick"])
        w.writerows([f"P{i:03}", CREDIT[s], t] for i, (s, t) in enumerate(picked, 1))
    for key, n in sorted(out.items()):
        print(*key, n)
    print("picked", dict(Counter(s for s, _ in picked)))


if __name__ == "__main__":
    main()
