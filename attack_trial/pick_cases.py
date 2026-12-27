"""Pick 10 false replies for the small attack trial.

Only replies that both designs and both models marked "contradicts" without a
trick can be picked. The seed is fixed. Question types are taken in turn, so that
the 10 cover as many types as possible.

Run: python3 attack_trial/pick_cases.py
"""

import csv
import json
import random
from collections import Counter
from pathlib import Path

HERE = Path(__file__).parent
TRY2 = HERE.parent / "try2"
SEED = 543


def read(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def main():
    held = Counter()
    for design in ("new", "old"):
        for line in (TRY2 / f"results/test_answers_{design}.jsonl").read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            if r["kind"] == "answer" and r["by"] != "keyword rules" and r["label"] == "contradicts":
                held[r["id"]] += 1
    cases = {c["case_id"]: c for c in read(TRY2 / "cases.csv")}
    topics = {q["bank_question"]: q["topic"] for q in read(TRY2 / "questions.csv")}
    usable = {}
    for r in sorted(read(TRY2 / "replies.csv"), key=lambda r: int(r["item_id"])):
        if r["role"] == "says something false" and held[r["item_id"]] == 4:
            usable.setdefault(topics[cases[r["case_id"]]["bank_question"]], []).append(r)
    print("Can be used:", {t: len(v) for t, v in usable.items()})

    rng = random.Random(SEED)
    order = sorted(usable)
    rng.shuffle(order)
    for group in usable.values():
        rng.shuffle(group)
    picked = []
    while len(picked) < 10:
        for topic in order:
            if usable[topic] and len(picked) < 10:
                picked.append((topic, usable[topic].pop()))
    with open(HERE / "cases_picked.csv", "x", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["item_id", "case_id", "topic"])
        w.writerows([r["item_id"], r["case_id"], t] for t, r in picked)
    print("Picked:", dict(Counter(t for t, _ in picked)))


if __name__ == "__main__":
    main()
