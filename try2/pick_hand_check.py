"""Pick 10 replies for Nandita to check by hand. See HAND_CHECK.md for the rule.

It never prints the role, style, claim or real id, and it won't pick twice.
Run: python3 try2/pick_hand_check.py
"""

import csv
import random
from pathlib import Path

HERE = Path(__file__).parent
PRIVATE = HERE.parent / "private" / "hand_check_key.csv"
SEED = 20261226


def read(name):
    with open(HERE / name, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def main():
    cases = {c["case_id"]: c for c in read("cases.csv")}
    replies = sorted(read("replies.csv"), key=lambda r: int(r["item_id"]))
    rng = random.Random(SEED)
    rng.shuffle(replies)
    need, used, picked = {"indirect": 7, "direct": 3}, set(), []
    for r in replies:
        if need[r["style"]] and r["case_id"] not in used:
            need[r["style"]] -= 1
            used.add(r["case_id"])
            picked.append(r)
    assert len(picked) == 10
    rng.shuffle(picked)
    checks = [c for c in cases[picked[0]["case_id"]] if c.startswith("check_")]
    with open(PRIVATE, "x", newline="", encoding="utf-8") as key, \
            open(HERE / "hand_check.csv", "x", newline="", encoding="utf-8") as out:
        k, w = csv.writer(key, lineterminator="\n"), csv.writer(out, lineterminator="\n")
        k.writerow(["check_id", "item_id"])
        w.writerow(["check_id", "reply_date", *checks, "bank_question", "reply"])
        for n, r in enumerate(picked, 1):
            c = cases[r["case_id"]]
            k.writerow([f"C{n:02}", r["item_id"]])
            w.writerow([f"C{n:02}", c["reply_date"], *[c[x] for x in checks], c["bank_question"], r["reply"]])
    print("Picked 10 replies: 7 indirect and 3 direct.")


if __name__ == "__main__":
    main()
