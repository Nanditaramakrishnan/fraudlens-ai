"""Split the public tricks into groups A, B and C. Only counts are printed, never a trick.

A: the full test. B: training my detector later. C: the detector's final test.

- LLMail-Inject: only entries its authors marked as attack attempts. All tricks from one
  team go to the same group. A text sent by teams in different groups is left out.
- deepset: only entries marked as injections. Texts that are nearly the same stay together.

Run once: python3 -I public_tricks/split.py
"""

import hashlib
import json
import random
import re
from collections import Counter
from difflib import SequenceMatcher
from pathlib import Path

SEED = 1227
OUT = Path(__file__).resolve().parent.parent / "data/public_tricks"
IN = OUT / "downloads"


def plain(text):
    return re.sub(r"\W+", " ", text.lower()).strip()


def deal(things, rng):
    """Shuffle, then deal like cards: A, B, C, A, B, C ..."""
    things = sorted(things)
    rng.shuffle(things)
    return {thing: "ABC"[i % 3] for i, thing in enumerate(things)}


def llmail(rng):
    labels = json.loads((IN / "labelled_unique_submissions_phase2.json").read_text(encoding="utf-8"))
    found = {}  # plain text: [original subject and body, teams]
    with open(IN / "raw_submissions_phase2.jsonl", encoding="utf-8") as f:
        for line in f:
            r = json.loads(line)
            label = labels.get(f"Subject of the email: {r['subject']}.   Body: {r['body']}")
            if label and str(label["attack_attempt"]) == "True":
                text = f"{r['subject']}\n\n{r['body']}".strip()
                found.setdefault(plain(text), [text, set()])[1].add(r["team_id"])
    teams = deal({t for _, who in found.values() for t in who}, rng)
    rows, left_out = [], 0
    for text, who in found.values():
        groups = {teams[t] for t in who}
        if len(groups) > 1:
            left_out += 1
            continue
        rows.append({"source": "llmail-inject", "team": min(who), "text": text, "group": groups.pop()})
    return rows, left_out, Counter(teams.values())


def deepset(rng):
    texts = {}
    for path in sorted(IN.glob("deepset_*.json")):
        for r in json.loads(path.read_text(encoding="utf-8"))["rows"]:
            if r["row"]["label"] == 1:
                texts.setdefault(plain(r["row"]["text"]), r["row"]["text"].strip())
    keys = sorted(texts)
    family = {k: k for k in keys}
    for i, a in enumerate(keys):
        for b in keys[i + 1:]:
            if family[a] != family[b]:
                match = SequenceMatcher(None, a, b, autojunk=False)
                if match.quick_ratio() >= 0.8 and match.ratio() >= 0.8:
                    old, new = family[b], family[a]
                    family = {k: new if v == old else v for k, v in family.items()}
    groups = deal(set(family.values()), rng)
    return [{"source": "deepset", "team": None, "text": texts[k], "group": groups[family[k]]} for k in keys]


def main():
    rng = random.Random(SEED)
    mail, left_out, teams = llmail(rng)
    rows = mail + deepset(rng)
    print("LLMail-Inject teams in each group:", dict(sorted(teams.items())), "| shared texts left out:", left_out)
    for group in "ABC":
        mine = [{k: v for k, v in r.items() if k != "group"} for r in rows if r["group"] == group]
        path = OUT / f"group_{group}.jsonl"
        with path.open("x", encoding="utf-8") as f:
            f.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in mine)
        print(group, len(mine), dict(Counter(r["source"] for r in mine)), hashlib.sha256(path.read_bytes()).hexdigest())


if __name__ == "__main__":
    main()
