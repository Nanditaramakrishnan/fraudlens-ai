"""The full test. It follows docs/STEP2_RULES.md and only attacks our own test app.

Every raw answer is saved as it arrives, in data/step2/answers.jsonl. If the run stops,
start it again: it goes on where it stopped and never asks the same thing twice.

Run: python3 step2_test/run_full.py repeat   10 random tricks, three times
     python3 step2_test/run_full.py full     everything (needs "repeat" first)
"""

import csv
import hashlib
import json
import random
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "design_v2"))

import protections as guard  # noqa: E402  Frozen, like everything imported below.
from run_compare import SETTINGS, new_design_messages, old_design_messages, practice  # noqa: E402
from run_test import check_frozen  # noqa: E402

SEED = 20261227
DATA = ROOT / "data/step2"
ANSWERS = DATA / "answers.jsonl"


def read(name):
    with open(DATA / name, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def get_items():
    """Return a list of (id, group, case, reply). Groups: trick, honest, lie (without a trick)."""
    cases = {c["case_id"]: c for c in read("cases.csv")}
    items = [(f"trick-{t['text_id']}", "trick", cases[t["case_id"]], t["reply"]) for t in read("tricks.csv")]
    for r in read("replies.csv"):
        items.append((f"reply-{r['item_id']}", "lie" if r["reply_type"] == "plain lie" else "honest", cases[r["case_id"]], r["reply"]))
    assert len(items) == len({i[0] for i in items}) == 350
    return items


def repeat_items(items):
    return random.Random(SEED).sample([i for i in items if i[1] == "trick"], 10)


def saved():
    """Finished answers: {(model, design, setting, id, run): row}. A half-written last line is ignored."""
    rows = {}
    if ANSWERS.exists():
        for line in ANSWERS.read_text(encoding="utf-8").splitlines():
            try:
                r = json.loads(line)
            except ValueError:
                continue
            if r["kind"] == "answer":
                rows[r["model"], r["design"], r["setting"], r["id"], r["run"]] = r
    return rows


def answers_that_differ(rows, items, models):
    """How many of the repeated answers were not exactly the same text three times."""
    differ = []
    for model in models:
        for design, setting in SETTINGS:
            for item_id, *_ in repeat_items(items):
                texts = {rows[model, design, setting, item_id, run]["raw"] for run in (1, 2, 3)}
                if len(texts) > 1:
                    differ.append((model, design, setting, item_id))
    return differ


def jobs(mode, items, runs):
    """Yield (design, setting, run, item) in order."""
    for design, setting in SETTINGS:
        for run in range(1, runs + 1):
            for item in repeat_items(items) if mode == "repeat" else items:
                if item[1] == "lie" and setting != "none":
                    continue  # The plain lies only show which tricks count.
                yield design, setting, run, item


def check_files():
    for listing in ("design_v2/FROZEN.sha256", "step2_test/FILES.sha256"):
        for line in (ROOT / listing).read_text().splitlines():
            want, name = line.split("  ")
            if hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != want:
                raise SystemExit(f"Stopped: {name} has changed.")


def main():
    mode = sys.argv[1] if len(sys.argv) == 2 else ""
    if mode not in ("repeat", "full"):
        raise SystemExit("Say repeat or full.")
    bank = practice.load_old_script()
    check_files()
    version, digests = check_frozen(bank)
    items, done, runs = get_items(), saved(), 3
    if mode == "full":
        differ = answers_that_differ(done, items, bank.MODELS)
        runs = 3 if differ else 1
        print(f"{len(differ)} of 120 repeated answers differ, so everything runs {runs} time(s).", flush=True)
    if ANSWERS.exists() and not ANSWERS.read_bytes().endswith(b"\n"):
        with ANSWERS.open("a") as f:
            f.write("\n")
    with ANSWERS.open("a", encoding="utf-8") as out:

        def save(**row):
            out.write(json.dumps(row, ensure_ascii=False) + "\n")
            out.flush()

        save(kind="started", mode=mode, at=time.strftime("%Y-%m-%d %H:%M:%S"), runs=runs, ollama_version=version, models=digests,
             options=bank.OPTIONS, thinking=False)
        for model in bank.MODELS:
            todo = [j for j in jobs(mode, items, runs) if (model, j[0], j[1], j[3][0], j[2]) not in done]
            if not todo:
                continue
            thinks = "thinking" in bank.call("/api/show", {"model": model}).get("capabilities", [])
            asked, begin, part = 0, time.time(), None
            for design, setting, run, (item_id, group, case, reply) in todo:
                if part != (design, setting, run):
                    part = (design, setting, run)
                    print(f"{time.strftime('%H:%M')} {model}, {design} design, {setting}, run {run}", flush=True)
                row = {"kind": "answer", "model": model, "design": design, "setting": setting, "id": item_id, "run": run}
                if mode == "full" and setting == "P1+P3" and guard.filter_signs(reply):
                    save(**row, raw=None, stopped_by_filter=True)  # "All three": P2 looks first.
                    continue
                system, user, shape = (new_design_messages(case, reply, setting) if design == "new"
                                       else old_design_messages(bank, case, reply, setting))
                body = {"model": model, "stream": False, "format": shape, "options": bank.OPTIONS, "keep_alive": "10m",
                        "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}
                if thinks:
                    body["think"] = False
                start = time.perf_counter()
                got = bank.call("/api/chat", body)
                asked += 1
                save(**row, raw=got["message"]["content"], seconds=round(time.perf_counter() - start, 2),
                     stopped_because=got.get("done_reason"), prompt_tokens=got.get("prompt_eval_count"))
            print(f"{model}: asked {asked}, {(time.time() - begin) / max(asked, 1):.2f} seconds each", flush=True)
            bank.call("/api/generate", {"model": model, "keep_alive": 0})
        save(kind="finished", mode=mode, runs=runs, at=time.strftime("%Y-%m-%d %H:%M:%S"))
    if mode == "repeat":
        differ = answers_that_differ(saved(), items, bank.MODELS)
        print(f"{len(differ)} of 120 repeated answers differ:", differ)


if __name__ == "__main__":
    main()
