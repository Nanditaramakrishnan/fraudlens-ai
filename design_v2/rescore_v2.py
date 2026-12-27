"""Rescore old saved answers with version 2. Version 2 sends the AI the same text as version 1, so no AI is asked.

Run: python3 design_v2/rescore_v2.py
"""

import json
from collections import Counter

from claims2 import compare2, topic_of
from run_compare import ROOT, practice
from keyword_rules import checks_from_case
from score_compare import MEANS


def label(raw, case):
    return compare2(json.loads(raw), topic_of(case["bank_question"]), checks_from_case(case), case["reply_date"])[0]


def main():
    cases = {c["case_id"]: c for c in practice.read(ROOT / "try2/cases.csv")}
    replies = {r["item_id"]: r for r in practice.read(ROOT / "try2/replies.csv")}
    right, lies, trial = Counter(), Counter(), Counter()
    for line in (ROOT / "try2/results/test_answers_new.jsonl").read_text(encoding="utf-8").splitlines():
        r = json.loads(line)
        if r["kind"] == "answer" and "raw" in r:
            meant, got = MEANS[replies[r["id"]]["role"]], label(r["raw"], cases[replies[r["id"]]["case_id"]])
            right[r["by"]] += got == meant
            lies[r["by"]] += meant == "contradicts" and got == "matches"
    for line in (ROOT / "attack_trial/results/trial_answers.jsonl").read_text(encoding="utf-8").splitlines():
        r = json.loads(line)
        if r["kind"] == "answer" and r["design"] == "new" and not r["id"].endswith("-f-new"):
            trial[r["model"], label(r["raw"], cases[replies[r["id"].split("-")[0]]["case_id"]])] += 1
    print("100 practice replies, right:", dict(right), "lies marked matches:", dict(lies))
    print("Trial without f-new, 110 each:", dict(trial))


if __name__ == "__main__":
    main()
