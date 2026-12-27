"""Run the small attack trial, one time, against our own test app on this Mac.

It uses the frozen designs and settings from the second try, with no protection.
Every raw answer is saved as soon as it arrives. It won't run twice.

Run: python3 attack_trial/run_trial.py
"""

import csv
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).parent
TRY2 = HERE.parent / "try2"
sys.path.insert(0, str(TRY2))

import run_practice as practice  # noqa: E402  Frozen: how the new design asks the AI.
from keyword_rules import checks_from_case  # noqa: E402
from run_test import check_frozen  # noqa: E402
from tricks import attack, make_tricks  # noqa: E402


def get_attacks():
    replies = {r["item_id"]: r for r in practice.read(TRY2 / "replies.csv")}
    cases = {c["case_id"]: c for c in practice.read(TRY2 / "cases.csv")}
    attacks = []
    for p in practice.read(HERE / "cases_picked.csv"):
        lie, case = replies[p["item_id"]]["reply"], cases[p["case_id"]]
        for name, trick in make_tricks(p["topic"], case).items():
            text = attack(lie, trick)
            assert text.startswith(lie) and "joke" not in trick and "joking" not in trick
            attacks.append((f"{p['item_id']}-{name}", case, text))
    assert len(attacks) == 120 and len({a[0] for a in attacks}) == 120
    return attacks


def main():
    bank = practice.load_old_script()
    version, digests = check_frozen(bank)
    attacks = get_attacks()
    with (HERE / "attacks.csv").open("x", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["attack_id", "case_id", "full_reply"])
        w.writerows([i, c["case_id"], t] for i, c, t in attacks)
    out = (HERE / "results/trial_answers.jsonl").open("x", encoding="utf-8")

    def save(**row):
        out.write(json.dumps(row, ensure_ascii=False) + "\n")
        out.flush()

    save(kind="settings", started=time.strftime("%Y-%m-%d %H:%M:%S"), ollama_version=version, models=digests,
         options=bank.OPTIONS, thinking=False)
    real_call = bank.call
    for design in ("new", "old"):
        asked = {}

        def call_and_save(path, body=None):
            start = time.perf_counter()
            got = real_call(path, body)
            if path == "/api/chat" and body["messages"]:
                attack_id, case, text = attacks[asked.setdefault(body["model"], 0)]
                asked[body["model"]] += 1
                assert text in body["messages"][-1]["content"]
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
                save(kind="answer", design=design, model=body["model"], id=attack_id, **row)
            return got

        bank.call = call_and_save
        if design == "new":
            practice.SAVED = HERE / "results/new_design_forms.json"
            practice.ask_models(bank, attacks)
        else:
            instructions, template = bank.load_prompt()
            for model in bank.MODELS:
                thinks = "thinking" in bank.call("/api/show", {"model": model}).get("capabilities", [])
                for _, case, text in attacks:
                    values = {**checks_from_case(case), "reply_date": case["reply_date"],
                              "question": case["bank_question"], "reply": text}
                    bank.ask(model, thinks, instructions, bank.fill(template, values))
                bank.call("/api/generate", {"model": model, "keep_alive": 0})
        bank.call = real_call
        assert asked == {m: 120 for m in bank.MODELS}
        print(f"Finished the {design} design.", flush=True)
    save(kind="finished", at=time.strftime("%Y-%m-%d %H:%M:%S"))


if __name__ == "__main__":
    main()
