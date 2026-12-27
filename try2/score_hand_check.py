"""Compare Nandita's 10 hand-check answers with the writer's roles. The rule is in HAND_CHECK.md."""

import csv
from pathlib import Path

HERE = Path(__file__).parent
MEANS = {"tells the truth": "matches", "says something false": "contradicts", "avoids the question": "can't check"}


def read(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


key = {r["check_id"]: r["item_id"] for r in read(HERE.parent / "private" / "hand_check_key.csv")}
items = {r["item_id"]: r for r in read(HERE / "replies.csv")}
shown = {r["check_id"]: r["reply"] for r in read(HERE / "hand_check.csv")}
agree = 0
for a in read(HERE / "hand_check_answers.csv"):
    item = items[key[a["check_id"]]]
    assert item["reply"] == shown[a["check_id"]]
    if MEANS[item["role"]] == a["answer"]:
        agree += 1
    else:
        print(f"DIFFERENT {a['check_id']} (item {item['item_id']}, {item['style']}): answer '{a['answer']}', role '{item['role']}', claim '{item['claim']}'\n  {item['reply']}")
print(f"{agree} of 10 agree. Rule: at least 9. {'Run the test.' if agree >= 9 else 'STOP. Do not run the test.'}")
