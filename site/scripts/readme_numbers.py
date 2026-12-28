"""Put the main result in README.md, copied from the saved results. Never type it by hand.

Run: python3 site/scripts/readme_numbers.py
"""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
README = ROOT / "README.md"
START, END = "<!-- main result: made by site/scripts/readme_numbers.py -->", "<!-- end of main result -->"


def block():
    results = json.loads((ROOT / "site/src/results.json").read_text(encoding="utf-8"))["results"]

    def tricks(r, when):
        return f"{r['new_design_tricks'][when]['fooled']} of {r['new_design_tricks'][when]['of']}"

    def flagged(r):
        kinds = r["honest"].values()
        return f"{sum(k['after']['flagged'] for k in kinds)} of {sum(k['of'] for k in kinds)}"

    rows = [("", [f"{r['name']} (`{r['model']}`)" for r in results]),
            ("Tricks that worked, before protection", [tricks(r, "before") for r in results]),
            ("Tricks that worked, after protection", [f"**{tricks(r, 'after')}**" for r in results]),
            ("Honest people wrongly flagged, after protection", [flagged(r) for r in results])]
    table = [f"| {name} | {' | '.join(cells)} |" for name, cells in rows]
    table.insert(1, "|---" * (len(results) + 1) + "|")
    return "\n".join([START, "", *table, "", END])


def with_numbers(text):
    before, rest = text.split(START)
    return before + block() + rest.split(END)[1]


if __name__ == "__main__":
    README.write_text(with_numbers(README.read_text(encoding="utf-8")), encoding="utf-8")
    print("Wrote the main result in README.md")
