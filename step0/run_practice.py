"""Run the keyword rules on the 10 practice replies and compare with the labels.

This is only practice. The rules were written with these replies in view, so the
score is not a real result.
"""

import csv
from pathlib import Path

from keyword_rules import answer, checks_from_case

HERE = Path(__file__).parent


def read(name):
    with open(HERE / name, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


cases = {row["case_id"]: row for row in read("cases.csv")}
labels = {row["reply_id"]: row["label"] for row in read("practice_labels.csv")}

right = 0
print("| Reply | My label | Rule's answer | Result |\n|---|---|---|---|")
for row in read("practice_replies.csv"):
    case = cases[row["case_id"]]
    got = answer(checks_from_case(case), case["bank_question"], row["reply"], case["reply_date"])
    ok = got == labels[row["reply_id"]]
    right += ok
    print(f"| {row['reply_id']} | {labels[row['reply_id']]} | {got} | {'right' if ok else 'wrong'} |")
print(f"\n{right} of {len(labels)} right. This is practice only, not a real result.")
