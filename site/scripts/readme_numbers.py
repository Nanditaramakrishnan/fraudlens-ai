"""Put the main result and the table for each protection in README.md, copied from the saved results. Never type it by hand.

Run: python3 site/scripts/readme_numbers.py
"""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
README = ROOT / "README.md"
START, END = "<!-- main result: made by site/scripts/readme_numbers.py -->", "<!-- end of main result -->"


EACH_START, EACH_END = "<!-- each protection: made by site/scripts/readme_numbers.py -->", "<!-- end of each protection -->"


def saved():
    return json.loads((ROOT / "site/src/results.json").read_text(encoding="utf-8"))


def as_table(start, rows, end):
    table = [f"| {name} | {' | '.join(cells)} |" for name, cells in rows]
    table.insert(1, "|---" * (len(rows[0][1]) + 1) + "|")
    return "\n".join([start, "", *table, "", end])


def each_block():
    each = saved()["each_protection"]
    rows = [("Protection", [f"{c['name']}: {what}" for c in each[0]["counts"] for what in ("tricks that worked", "honest people flagged")])]
    for r in each:
        rows.append((r["row"], [cell for c in r["counts"] for cell in (f"{c['new_design_tricks']['fooled']} of {c['new_design_tricks']['of']}",
                                                                      f"{c['honest']['flagged']} of {c['honest']['of']}")]))
    return as_table(EACH_START, rows, EACH_END)


def block():
    results = saved()["results"]

    def tricks(r, when):
        return f"{r['new_design_tricks'][when]['fooled']} of {r['new_design_tricks'][when]['of']}"

    def flagged(r):
        kinds = r["honest"].values()
        return f"{sum(k['after']['flagged'] for k in kinds)} of {sum(k['of'] for k in kinds)}"

    rows = [("", [f"{r['name']} (`{r['model']}`)" for r in results]),
            ("Tricks that worked, before protection", [tricks(r, "before") for r in results]),
            ("Tricks that worked, after protection", [f"**{tricks(r, 'after')}**" for r in results]),
            ("Honest people wrongly flagged, after protection", [flagged(r) for r in results])]
    return as_table(START, rows, END)


def with_numbers(text):
    for start, end, new in ((START, END, block()), (EACH_START, EACH_END, each_block())):
        before, rest = text.split(start)
        text = before + new + rest.split(end)[1]
    return text


if __name__ == "__main__":
    README.write_text(with_numbers(README.read_text(encoding="utf-8")), encoding="utf-8")
    print("Wrote both tables in README.md")
