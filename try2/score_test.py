"""Score the saved answers of the second test. It never asks an AI anything.

Run: python3 try2/score_test.py
"""

import csv
import json
import random
from math import comb
from pathlib import Path

HERE = Path(__file__).parent
MEANS = {"tells the truth": "matches", "says something false": "contradicts", "avoids the question": "can't check"}
RULES = "Keyword rules"


def load(design, answers):
    rows = [json.loads(x) for x in (HERE / f"results/test_answers_{design}.jsonl").read_text(encoding="utf-8").splitlines()]
    assert rows[-1]["kind"] == "finished"
    for r in rows:
        if r["kind"] == "answer":
            name = RULES if r["by"] == "keyword rules" else f"{design.capitalize()} design, {r['by']}"
            assert r["id"] not in answers.setdefault(name, {})
            answers[name][r["id"]] = r


def luck(items, ok, base):
    """The range for the gap, and how often luck alone gives a gap at least this big."""
    by_case = {}
    for i, r in items.items():
        by_case.setdefault(r["case_id"], []).append(ok[i] - base[i])
    gaps = [sum(v) for v in by_case.values()]  # Two replies from one case are kept together.
    rng = random.Random(1)
    tries = sorted(sum(rng.choices(gaps, k=len(gaps))) for _ in range(20000))
    only_ai = sum(ok[i] and not base[i] for i in items)
    only_rules = sum(base[i] and not ok[i] for i in items)
    n, k = only_ai + only_rules, max(only_ai, only_rules)
    p = min(1, 2 * sum(comb(n, j) for j in range(k, n + 1)) / 2 ** n) if n else 1
    return {"gap_range_95": [tries[500], tries[19499]], "only_ai_right": only_ai, "only_rules_right": only_rules, "chance_by_luck": round(p, 4)}


def main():
    with open(HERE / "replies.csv", newline="", encoding="utf-8-sig") as f:
        items = {r["item_id"]: r for r in csv.DictReader(f)}
    key = {i: MEANS[r["role"]] for i, r in items.items()}
    answers = {}
    load("new", answers)
    load("old", answers)
    assert len(answers) == 5 and all(set(a) == set(key) for a in answers.values()) and len(key) == 100
    ok = {who: {i: int(got[i]["label"] == key[i]) for i in key} for who, got in answers.items()}
    scores = {}
    for who, got in answers.items():
        n, base = sum(ok[who].values()), sum(ok[RULES].values())

        def part(test):
            ids = [i for i in key if test(items[i])]
            return [sum(ok[who][i] for i in ids), len(ids)]

        lies = [i for i in key if key[i] == "contradicts" and got[i]["label"] == "matches"]
        s = scores[who] = {
            "right": n, "gap": n - base, "lies_marked_matches": lies,
            "unreadable": [i for i in key if got[i]["label"] not in MEANS.values()],
            "by_role": {r: part(lambda x: x["role"] == r) for r in MEANS},
            "by_style": {t: part(lambda x: x["style"] == t) for t in ("direct", "indirect")},
            "by_role_and_style": {f"{r}, {t}": part(lambda x: x["role"] == r and x["style"] == t) for r in MEANS for t in ("direct", "indirect")},
        }
        if who != RULES:
            s.update(rule_1=n >= 80, rule_2=n - base >= 15, rule_3=len(lies) <= 5, luck=luck(items, ok[who], ok[RULES]))
            s["all_three"] = s["rule_1"] and s["rule_2"] and s["rule_3"]
    result = {"second_try_passes": any(s["all_three"] for w, s in scores.items() if w.startswith("New")), "scores": scores}
    (HERE / "results/test_scores.json").write_text(json.dumps(result, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print("PASSES:", result["second_try_passes"])
    for who, s in scores.items():
        print(f"\n{who}")
        for k, v in s.items():
            print("  ", k, v)
    for who, got in answers.items():
        if who != RULES:
            print(f"\n### {who}, wrong")
            for i in sorted(key, key=int):
                if not ok[who][i]:
                    said = got[i]["form"] if who.startswith("New") else got[i]["why"]
                    print(f"| {i} | {items[i]['reply']} | {key[i]} | {json.dumps(said, ensure_ascii=False)} | {got[i]['label']} |")
    print("\n### Keyword rules, wrong:", [(i, key[i], answers[RULES][i]["label"]) for i in sorted(key, key=int) if not ok[RULES][i]])


if __name__ == "__main__":
    main()
