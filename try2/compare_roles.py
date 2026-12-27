"""Compare Nandita's final labels with the writer's roles for the first 40 test replies.

Run: python3 try2/compare_roles.py
The link list is private, so the result is also saved in try2/results/roles.csv.
"""

import csv
import re
from pathlib import Path

ROOT = Path(__file__).parent.parent
MEANS = {"tells the truth": "matches", "says something false": "contradicts", "avoids the question": "can't check"}


def read(name):
    with open(ROOT / name, newline="", encoding="utf-8") as f:
        return {r["label_id"]: r for r in csv.DictReader(f)}


def main():
    sheet = (ROOT / "step0/sheets/claude_test.txt").read_text(encoding="utf-8")
    role = {i: (r, s) for i, r, s in re.findall(r"^(\d+) of 40\nCase: \w+\nRole: (.+)\nStyle: (\w+)$", sheet, re.M)}
    key, final, first = read("private/label_key.csv"), read("step0/test_labels.csv"), read("step0/test_labels_first.csv")
    replies = read("step0/labelling_copy.csv")
    lines, agree, agree_first = ["label_id,role,style,final_label,agrees"], 0, 0
    for i in sorted(final):
        r, style = role[key[i]["item_id"]]
        same = MEANS[r] == final[i]["label"]
        agree += same
        agree_first += MEANS[r] == first[i]["label"]
        lines.append(f"{i},{r},{style},{final[i]['label']},{'yes' if same else 'no'}")
        if not same:
            print(f"DIFFERENT {i}: role '{r}', label '{final[i]['label']}': {replies[i]['reply']}")
    (ROOT / "try2/results/roles.csv").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Final labels agree with the roles: {agree} of 40. First labels: {agree_first} of 40.")


if __name__ == "__main__":
    main()
