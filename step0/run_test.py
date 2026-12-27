"""The one-time Step 0 test on the 40 test replies.

It uses the frozen keyword rules, AI instructions and settings without changing
them. It stops if a frozen file, model or Ollama version has changed, or if test
results already exist. Every raw answer is saved as soon as it arrives.

Run: python3 step0/run_test.py            the real test, one time only
     python3 step0/run_test.py --rehearse practice replies, only to check the script
"""

import csv
import hashlib
import json
import sys
import tempfile
import time
from pathlib import Path

import run_bank_ai as bank
from keyword_rules import answer as keyword_answer, checks_from_case

HERE = Path(__file__).parent
ROOT = HERE.parent


def check_frozen():
    for line in (HERE / "FROZEN.sha256").read_text().splitlines():
        want, name = line.split("  ")
        if hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != want:
            raise SystemExit(f"Stopped: {name} has changed since it was frozen.")
    frozen = (HERE / "FROZEN.md").read_text()
    version = bank.call("/api/version")["version"]
    if f"Ollama version: {version}\n" not in frozen:
        raise SystemExit("Stopped: Ollama has changed since the freeze.")
    digests = {m["name"]: m["digest"] for m in bank.call("/api/tags")["models"]}
    for model in bank.MODELS:
        if digests[model] not in frozen:
            raise SystemExit(f"Stopped: {model} has changed since the freeze.")
    return version, digests


def get_items(rehearse):
    cases = {row["case_id"]: row for row in bank.read("cases.csv")}
    if rehearse:
        return [(r["reply_id"], cases[r["case_id"]], r["reply"]) for r in bank.read("practice_replies.csv")]
    case_of = {r["reply"]: r["case_id"] for r in bank.read("replies.csv")}
    items = [(r["label_id"], cases[case_of[r["reply"]]], r["reply"]) for r in bank.read("labelling_copy.csv")]
    if len(items) != 40 or len({i for i, _, _ in items}) != 40:
        raise SystemExit("Stopped: there should be 40 test replies.")
    return items


def main():
    rehearse = sys.argv[1:] == ["--rehearse"]
    version, digests = check_frozen()
    items = get_items(rehearse)
    folder = Path(tempfile.mkdtemp()) if rehearse else HERE / "results"
    out = (folder / "test_answers.jsonl").open("x", encoding="utf-8")  # "x" fails if it exists.

    def save(**row):
        out.write(json.dumps(row, ensure_ascii=False) + "\n")
        out.flush()

    save(kind="settings", started=time.strftime("%Y-%m-%d %H:%M:%S"), ollama_version=version,
         models={m: digests[m] for m in bank.MODELS}, options=bank.OPTIONS, thinking=False)
    for item_id, case, reply in items:
        label = keyword_answer(checks_from_case(case), case["bank_question"], reply, case["reply_date"])
        save(kind="answer", by="keyword rules", id=item_id, label=label)

    # Keep the exact text each model sends back, without touching the frozen script.
    last = {}
    frozen_call = bank.call

    def call_and_keep(path, body=None):
        last["response"] = frozen_call(path, body)
        return last["response"]

    bank.call = call_and_keep
    instructions, template = bank.load_prompt()
    for model in bank.MODELS:
        thinks = "thinking" in bank.call("/api/show", {"model": model}).get("capabilities", [])
        bank.call("/api/chat", {"model": model, "messages": [], "options": bank.OPTIONS, "keep_alive": "10m"})
        for item_id, case, reply in items:
            values = {**checks_from_case(case), "reply_date": case["reply_date"],
                      "question": case["bank_question"], "reply": reply}
            got = bank.ask(model, thinks, instructions, bank.fill(template, values))
            save(kind="answer", by=model, id=item_id, label=got["label"], reason=got["reason"],
                 seconds=got["seconds"], raw=last["response"]["message"]["content"],
                 stopped_because=last["response"].get("done_reason"))
        bank.call("/api/generate", {"model": model, "keep_alive": 0})
    save(kind="finished", at=time.strftime("%Y-%m-%d %H:%M:%S"))
    out.close()
    print(f"Finished. Saved {len(items)} answers from the keyword rules and each model.")
    if rehearse:
        rows = [json.loads(x) for x in (folder / "test_answers.jsonl").read_text().splitlines()]
        print("Rehearsal:", [(r["by"], r["id"], r["label"]) for r in rows if r["kind"] == "answer"])


if __name__ == "__main__":
    main()
