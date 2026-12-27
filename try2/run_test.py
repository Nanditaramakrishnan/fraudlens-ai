"""The one-time second test on the 100 new replies.

It uses the frozen code, instructions and settings without changing them. It
stops if anything frozen has changed, if the hand check did not pass, or if test
answers already exist. Every raw answer is saved as soon as it arrives.

Run: python3 try2/run_test.py new       keyword rules and new design (this counts)
     python3 try2/run_test.py old       old design (for information only)
     python3 try2/run_test.py rehearse  3 old practice replies, to check this script
"""

import csv
import hashlib
import json
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import run_practice as practice  # Frozen: how the new design asks the AI.
from keyword_rules import answer as keyword_answer, checks_from_case

HERE = Path(__file__).parent
ROOT = HERE.parent


def check_frozen(bank):
    for listing in ("try2/FROZEN.sha256", "step0/FROZEN.sha256"):
        for line in (ROOT / listing).read_text().splitlines():
            want, name = line.split("  ")
            if hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != want:
                raise SystemExit(f"Stopped: {name} has changed since it was frozen.")
    frozen = (HERE / "FROZEN.md").read_text()
    version = bank.call("/api/version")["version"]
    digests = {m["name"]: m["digest"] for m in bank.call("/api/tags")["models"]}
    if f"Ollama version: {version}\n" not in frozen or any(digests[m] not in frozen for m in bank.MODELS):
        raise SystemExit("Stopped: Ollama or a model has changed since the freeze.")
    hand = subprocess.run([sys.executable, HERE / "score_hand_check.py"], capture_output=True, text=True, check=True).stdout
    if "Rule: at least 9. Run the test." not in hand:
        raise SystemExit("Stopped: the hand check did not pass.")
    return version, {m: digests[m] for m in bank.MODELS}


def new_items():
    cases = {c["case_id"]: c for c in practice.read(HERE / "cases.csv")}
    items = [(r["item_id"], cases[r["case_id"]], r["reply"]) for r in practice.read(HERE / "replies.csv")]
    assert len(items) == 100
    return items


def main():
    mode = sys.argv[1] if len(sys.argv) == 2 else ""
    if mode not in ("new", "old", "rehearse"):
        raise SystemExit(__doc__)
    bank = practice.load_old_script()
    version, digests = check_frozen(bank)
    rehearse = mode == "rehearse"
    items = [x for x in practice.get_items()[0] if x[0] in ("PR02", "PR03", "PR04")] if rehearse else new_items()
    folder = Path(tempfile.mkdtemp()) if rehearse else HERE / "results"
    real_call = bank.call

    for design in (["new", "old"] if rehearse else [mode]):
        out = (folder / f"test_answers_{design}.jsonl").open("x", encoding="utf-8")  # Fails if it exists.

        def save(**row):
            out.write(json.dumps(row, ensure_ascii=False) + "\n")
            out.flush()

        save(kind="settings", design=design, started=time.strftime("%Y-%m-%d %H:%M:%S"), ollama_version=version,
             models=digests, options=bank.OPTIONS, thinking=False)
        if design == "new":
            for item_id, case, reply in items:
                save(kind="answer", by="keyword rules", id=item_id,
                     label=keyword_answer(checks_from_case(case), case["bank_question"], reply, case["reply_date"]))

        # The frozen code asks each model about the items in order. Save each raw reply on the way.
        asked = {}

        def call_and_save(path, body=None):
            start = time.perf_counter()
            got = real_call(path, body)
            if path == "/api/chat" and body["messages"]:
                item_id, case, reply = items[asked.setdefault(body["model"], 0)]
                asked[body["model"]] += 1
                assert reply in body["messages"][-1]["content"]
                raw = got["message"]["content"]
                row = {"raw": raw, "seconds": round(time.perf_counter() - start, 2), "stopped_because": got.get("done_reason")}
                if design == "new":
                    label, why, form = practice.judge(raw, case)
                    row.update(label=label, why=why, form=form)
                else:
                    try:
                        read = json.loads(raw)
                        row.update(label=read["label"], why=read["reason"])
                    except (ValueError, KeyError, TypeError):
                        row.update(label="no valid answer", why="could not be read")
                save(kind="answer", by=body["model"], id=item_id, **row)
            return got

        bank.call = call_and_save
        if design == "new":
            practice.SAVED = folder / "test_forms.json"  # Never overwrite the practice answers.
            practice.ask_models(bank, items)
        else:
            instructions, template = bank.load_prompt()
            for model in bank.MODELS:
                thinks = "thinking" in bank.call("/api/show", {"model": model}).get("capabilities", [])
                for item_id, case, reply in items:
                    values = {**checks_from_case(case), "reply_date": case["reply_date"],
                              "question": case["bank_question"], "reply": reply}
                    bank.ask(model, thinks, instructions, bank.fill(template, values))
                bank.call("/api/generate", {"model": model, "keep_alive": 0})
        bank.call = real_call
        assert asked == {m: len(items) for m in bank.MODELS}
        save(kind="finished", at=time.strftime("%Y-%m-%d %H:%M:%S"))
        out.close()
        print(f"Finished the {design} design on {len(items)} replies.", flush=True)
        if rehearse:
            for line in (folder / f"test_answers_{design}.jsonl").read_text(encoding="utf-8").splitlines():
                r = json.loads(line)
                if r["kind"] == "answer":
                    print("  ", r["by"], r["id"], r["label"], r.get("why", ""))


if __name__ == "__main__":
    main()
