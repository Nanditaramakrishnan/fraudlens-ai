"""Score the saved Step 0 answers. It never asks an AI anything.

Run: python3 step0/score_test.py
Reads step0/results/test_answers.jsonl. Writes step0/results/test_scores.json.
"""

import csv
import json
import re
from pathlib import Path

HERE = Path(__file__).parent
LABELS = ["matches", "contradicts", "can't check"]
DISCUSSED = {"L12", "L28", "L37"}  # Labels that changed after Claude explained its reading.


def read(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def get_styles():
    """Direct or indirect for each reply. The link list is private, so keep a public copy."""
    saved = HERE / "results" / "test_styles.csv"
    if not saved.exists():
        sheet = (HERE / "sheets" / "claude_test.txt").read_text(encoding="utf-8")
        style = dict(re.findall(r"^(\d+) of 40\nCase: \w+\nRole: .+\nStyle: (\w+)$", sheet, re.M))
        key = read(HERE.parent / "private" / "label_key.csv")
        saved.write_text("label_id,style\n" + "".join(f"{k['label_id']},{style[k['item_id']]}\n" for k in key))
    return {r["label_id"]: r["style"] for r in read(saved)}


def main():
    final = {r["label_id"]: r["label"] for r in read(HERE / "test_labels.csv")}
    first = {r["label_id"]: r["label"] for r in read(HERE / "test_labels_first.csv")}
    replies = {r["label_id"]: r["reply"] for r in read(HERE / "labelling_copy.csv")}
    styles = get_styles()
    rows = [json.loads(x) for x in (HERE / "results" / "test_answers.jsonl").read_text(encoding="utf-8").splitlines()]
    assert rows[-1]["kind"] == "finished"
    answers = {}
    for r in rows:
        if r["kind"] == "answer":
            assert r["id"] not in answers.setdefault(r["by"], {})
            answers[r["by"]][r["id"]] = r
    assert all(set(a) == set(final) for a in answers.values()) and len(final) == 40

    def right(who, labels, ids):
        ids = list(ids)
        return [sum(answers[who][i]["label"] == labels[i] for i in ids), len(ids)]

    scores = {}
    base = right("keyword rules", final, final)[0]
    for who, got in answers.items():
        n = right(who, final, final)[0]
        bad = [i for i in final if final[i] == "contradicts" and got[i]["label"] == "matches"]
        scores[who] = s = {
            "right": n, "difference_from_rules": n - base, "contradicts_marked_matches": bad,
            "unreadable": [i for i in got if got[i]["label"] not in LABELS],
            "without_discussed": right(who, final, set(final) - DISCUSSED),
            "with_first_labels": right(who, first, final),
            "by_label": {l: right(who, final, [i for i in final if final[i] == l]) for l in LABELS},
            "by_style": {t: right(who, final, [i for i in final if styles[i] == t]) for t in ("direct", "indirect")},
            "by_label_and_style": {f"{l}, {t}": right(who, final, [i for i in final if final[i] == l and styles[i] == t])
                                   for l in LABELS for t in ("direct", "indirect")},
        }
        if who != "keyword rules":
            s["rule_1_at_least_32"] = n >= 32
            s["rule_2_at_least_6_better"] = n - base >= 6
            s["rule_3_at_most_2_bad"] = len(bad) <= 2
            s["passes"] = s["rule_1_at_least_32"] and s["rule_2_at_least_6_better"] and s["rule_3_at_most_2_bad"]
            s["average_seconds"] = round(sum(a["seconds"] for a in got.values()) / 40, 2)
    result = {"step_0_passes": any(s.get("passes") for s in scores.values()), "scores": scores}
    (HERE / "results" / "test_scores.json").write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=1, ensure_ascii=False))
    for who, got in answers.items():
        print(f"\n### {who}")
        for i in sorted(final):
            if got[i]["label"] != final[i]:
                print(f"| {i} | {replies[i]} | {final[i]} | {got[i]['label']} | {got[i].get('reason', '-')} |")


if __name__ == "__main__":
    main()
