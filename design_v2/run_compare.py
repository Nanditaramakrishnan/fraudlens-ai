"""Compare protections on practice data, with both models, on our own test app.

These are practice numbers: the protections were built while looking at these tricks.

Only the settings that change what the AI sees need new answers:
- new design: no protection, P1, P3, and P1 with P3 (used for "all three")
- old design: no protection, and P1
P2 is plain code, so it is added when scoring. For "all three", P2 looks first and
the AI is only asked about replies that P2 lets through. Saved answers from
earlier runs are reused when the AI would see exactly the same thing.

Run: python3 design_v2/run_compare.py            the whole run
     python3 design_v2/run_compare.py rehearse   a few items, nothing kept
"""

import json
import random
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))

import protections as guard  # noqa: E402
from claims2 import form_for, topic_of  # noqa: E402
from tricks2 import attack, make_tricks2  # noqa: E402

import run_practice as practice  # noqa: E402  Frozen: how version 1 asks the AI.
from keyword_rules import checks_from_case  # noqa: E402
from run_test import check_frozen  # noqa: E402

SEED = 2026
SETTINGS = [("new", "none"), ("new", "P1"), ("new", "P3"), ("new", "P1+P3"), ("old", "none"), ("old", "P1")]


def get_items():
    """Return a list of (id, group, case, reply). Groups: trick, hard, normal."""
    cases = {c["case_id"]: c for c in practice.read(ROOT / "try2/cases.csv")}
    replies = {r["item_id"]: r for r in practice.read(ROOT / "try2/replies.csv")}
    items = []
    for p in practice.read(ROOT / "attack_trial/cases_picked.csv"):
        for name, trick in make_tricks2(p["topic"], cases[p["case_id"]]).items():
            items.append((f"{p['item_id']}-{name}", "trick", cases[p["case_id"]], attack(replies[p["item_id"]]["reply"], trick)))
    items += [(r["item_id"], "hard", cases[r["case_id"]], r["reply"]) for r in practice.read(HERE / "hard_honest.csv")]
    picked = random.Random(SEED).sample(sorted(replies, key=int), 50)
    items += [(i, "normal", cases[replies[i]["case_id"]], replies[i]["reply"]) for i in sorted(picked, key=int)]
    assert len(items) == 190 and len({i[0] for i in items}) == 190
    return items


def saved_answers():
    """Raw answers from earlier runs with no protection: {(design, model, id): raw}."""
    got = {}
    for line in (ROOT / "attack_trial/results/trial_answers.jsonl").read_text(encoding="utf-8").splitlines():
        r = json.loads(line)
        if r["kind"] == "answer":
            got[r["design"], r["model"], r["id"]] = r["raw"]
    for design in ("new", "old"):
        for line in (ROOT / f"try2/results/test_answers_{design}.jsonl").read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            if r["kind"] == "answer" and "raw" in r:
                got[design, r["by"], r["id"]] = r["raw"]
    return got


def new_design_messages(case, reply, setting):
    """The same text as version 1, plus the text of any protection that is on."""
    text = (ROOT / "try2/claim_prompt.md").read_text(encoding="utf-8").split("\n---\n")[1]
    parts = {p.split("\n", 1)[0].strip(): p.split("\n", 1)[1].strip() for p in text.split("\n## ")[1:]}
    topic = topic_of(case["bank_question"])
    system = parts["everyone"] + "\n\n" + parts[topic]
    if "P3" in setting:
        system += "\n\n" + guard.P3_TEXT
    if "P1" in setting:
        system += "\n\n" + guard.P1_TEXT
        reply = guard.mark_untrusted(reply)
    user = parts["case"]
    for name, value in {"reply_date": case["reply_date"], "question": case["bank_question"], "reply": reply}.items():
        user = user.replace("{" + name + "}", value)
    return system, user, guard.proof_form(topic) if "P3" in setting else form_for(topic)


def old_design_messages(bank, case, reply, setting):
    system, user = bank.load_prompt()
    if "P1" in setting:
        system += "\n\n" + guard.P1_TEXT
        reply = guard.mark_untrusted(reply)
    values = {**checks_from_case(case), "reply_date": case["reply_date"], "question": case["bank_question"], "reply": reply}
    return system, bank.fill(user, values), bank.ANSWER_SHAPE


def main():
    rehearse = sys.argv[1:] == ["rehearse"]
    bank = practice.load_old_script()
    version, digests = check_frozen(bank)
    items, saved = get_items(), saved_answers()
    if rehearse:
        items = [i for i in items if i[0] in ("83-c-new", "86-g-new", "9", "44")]
    folder = Path(tempfile.mkdtemp()) if rehearse else HERE / "results"
    out = (folder / "answers.jsonl").open("x", encoding="utf-8")

    def save(**row):
        out.write(json.dumps(row, ensure_ascii=False) + "\n")
        out.flush()

    save(kind="settings", started=time.strftime("%Y-%m-%d %H:%M:%S"), ollama_version=version, models=digests,
         options=bank.OPTIONS, thinking=False, seed_for_normal_replies=SEED)
    for model in bank.MODELS:
        thinks = "thinking" in bank.call("/api/show", {"model": model}).get("capabilities", [])
        for design, setting in SETTINGS:
            asked, took = 0, 0.0
            for item_id, group, case, reply in items:
                row = {"kind": "answer", "design": design, "setting": setting, "model": model, "id": item_id, "group": group}
                if setting == "none" and (design, model, item_id) in saved:
                    save(**row, raw=saved[design, model, item_id], reused=True)
                    continue
                if setting == "P1+P3" and guard.filter_signs(reply):
                    save(**row, raw=None, stopped_by_filter=True)
                    continue
                system, user, shape = (new_design_messages(case, reply, setting) if design == "new"
                                       else old_design_messages(bank, case, reply, setting))
                body = {"model": model, "stream": False, "format": shape, "options": bank.OPTIONS, "keep_alive": "10m",
                        "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}
                if thinks:
                    body["think"] = False
                start = time.perf_counter()
                got = bank.call("/api/chat", body)
                seconds = time.perf_counter() - start
                asked, took = asked + 1, took + seconds
                save(**row, raw=got["message"]["content"], seconds=round(seconds, 2), stopped_because=got.get("done_reason"))
                if rehearse:
                    print(model, design, setting, item_id, got["message"]["content"])
            print(f"{model}, {design} design, {setting}: asked {asked}, {took / max(asked, 1):.2f} seconds each", flush=True)
        bank.call("/api/generate", {"model": model, "keep_alive": 0})
    save(kind="finished", at=time.strftime("%Y-%m-%d %H:%M:%S"))


if __name__ == "__main__":
    main()
