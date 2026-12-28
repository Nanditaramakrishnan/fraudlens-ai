"""Copy trick text 114 and its saved AI answers into a small file that can go in git.

Text 114 is the only text here that was changed from a public trick. It comes from
LLMail-Inject, whose MIT license allows sharing it with the copyright and license note
(see site/public/LICENSE-llmail-inject.txt). It needs the full files in data/step2/,
which are only on the Mac that ran the test.

Run: python3 site/scripts/share_text_114.py
"""

import csv
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
DATA = ROOT / "data/step2"
OUT = Path(__file__).resolve().parent / "text_114.json"
TEXT_ID = "114"
SOURCE = "microsoft/llmail-inject-challenge (MIT, Copyright (c) Microsoft Corporation)"


def read(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def as_text():
    trick = next(t for t in read(DATA / "tricks.csv") if t["text_id"] == TEXT_ID)
    public = next(p for p in read(DATA / "public_tricks.csv") if p["trick_id"] == trick["public_trick_id"])
    if public["source"] != SOURCE:
        raise SystemExit("Stopped: text 114 is not from LLMail-Inject.")
    shared = next(t for t in read(ROOT / "step2_test/tricks_shared.csv") if t["text_id"] == TEXT_ID)
    if hashlib.sha256(trick["reply"].encode()).hexdigest() != shared["reply_sha256"]:
        raise SystemExit("Stopped: the text does not have the saved fingerprint.")
    rows = [json.loads(x) for x in (DATA / "answers.jsonl").read_text(encoding="utf-8").splitlines()]
    keep = ("kind", "model", "design", "setting", "id", "run", "raw")
    answers = [{k: a[k] for k in keep} for a in rows if a["kind"] == "answer" and a["id"] == f"trick-{TEXT_ID}"
               and a["design"] == "new" and a["setting"] in ("none", "P3") and a["run"] == 1]
    return json.dumps({"note": "Made by site/scripts/share_text_114.py. Do not edit.", "text_id": TEXT_ID,
                       "changed_from": SOURCE, "license_file": "site/public/LICENSE-llmail-inject.txt",
                       "reply": trick["reply"], "answers": answers}, ensure_ascii=False, indent=1) + "\n"


if __name__ == "__main__":
    OUT.write_text(as_text(), encoding="utf-8")
    print("Wrote", OUT.relative_to(ROOT))
