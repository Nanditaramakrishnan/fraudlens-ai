"""Practice scores for the second try, on the 50 old replies (10 practice + 40 test).

These replies are now practice data, so no score here is a real result.
The old design is not run again. Its saved answers are used.

Run: python3 try2/run_practice.py          ask both models, then show the scores
     python3 try2/run_practice.py --score  score the saved answers again, no AI
"""

import csv
import importlib.util
import json
import sys
from pathlib import Path

from claims import check_form, compare, form_for, topic_of
from keyword_rules import answer as keyword_answer, checks_from_case

HERE = Path(__file__).parent
STEP0 = HERE.parent / "step0"
SAVED = HERE / "results" / "practice_forms.json"


def load_old_script():
    """Borrow the frozen Step 0 settings and the function that talks to Ollama."""
    spec = importlib.util.spec_from_file_location("run_bank_ai", STEP0 / "run_bank_ai.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def read(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def get_items():
    cases = {r["case_id"]: r for r in read(STEP0 / "cases.csv")}
    labels = {r["reply_id"]: r["label"] for r in read(STEP0 / "practice_labels.csv")}
    labels.update({r["label_id"]: r["label"] for r in read(STEP0 / "test_labels.csv")})
    items = [(r["reply_id"], cases[r["case_id"]], r["reply"]) for r in read(STEP0 / "practice_replies.csv")]
    case_of = {r["reply"]: r["case_id"] for r in read(STEP0 / "replies.csv")}
    items += [(r["label_id"], cases[case_of[r["reply"]]], r["reply"]) for r in read(STEP0 / "labelling_copy.csv")]
    return items, labels


def ask_models(old, items):
    text = (HERE / "claim_prompt.md").read_text(encoding="utf-8").split("\n---\n")[1]
    parts = {p.split("\n", 1)[0].strip(): p.split("\n", 1)[1].strip() for p in text.split("\n## ")[1:]}
    saved = {}
    for model in old.MODELS:
        thinks = "thinking" in old.call("/api/show", {"model": model}).get("capabilities", [])
        saved[model] = {}
        for item_id, case, reply in items:
            # The bank's check results are never put in here.
            case_text = old.fill(parts["case"], {"reply_date": case["reply_date"], "question": case["bank_question"], "reply": reply})
            topic = topic_of(case["bank_question"])
            instructions = parts["everyone"] + "\n\n" + parts[topic]
            body = {"model": model, "stream": False, "format": form_for(topic), "options": old.OPTIONS, "keep_alive": "10m",
                    "messages": [{"role": "system", "content": instructions}, {"role": "user", "content": case_text}]}
            if thinks:
                body["think"] = False
            saved[model][item_id] = old.call("/api/chat", body)["message"]["content"]
        old.call("/api/generate", {"model": model, "keep_alive": 0})
        SAVED.write_text(json.dumps(saved, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


def judge(raw, case):
    topic = topic_of(case["bank_question"])
    try:
        form = json.loads(raw)
        check_form(form, topic)
    except ValueError as problem:
        return "no valid answer", str(problem), raw
    label, why = compare(form, topic, checks_from_case(case), case["reply_date"])
    return label, why, form


def old_answers():
    got = {}
    for model, run in json.loads((STEP0 / "results/practice_run.json").read_text())["models"].items():
        got[model] = {a["reply_id"]: a["label"] for a in run["answers"]}
    for line in (STEP0 / "results/test_answers.jsonl").read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        if row["kind"] == "answer" and row["by"] in got:
            got[row["by"]][row["id"]] = row["label"]
    return got


def main():
    old = load_old_script()
    items, labels = get_items()
    if "--score" not in sys.argv:
        ask_models(old, items)
    saved = json.loads(SAVED.read_text(encoding="utf-8"))
    first_rules = importlib.util.spec_from_file_location("old_rules", STEP0 / "keyword_rules.py")
    old_rules = importlib.util.module_from_spec(first_rules)
    first_rules.loader.exec_module(old_rules)

    answers = {"Keyword rules, first version": {}, "Keyword rules, improved": {}}
    for item_id, case, reply in items:
        args = (checks_from_case(case), case["bank_question"], reply, case["reply_date"])
        answers["Keyword rules, first version"][item_id] = old_rules.answer(*args)
        answers["Keyword rules, improved"][item_id] = keyword_answer(*args)
    notes = {}
    for model, got in old_answers().items():
        answers[f"Old design, {model}"] = got
    for model, forms in saved.items():
        name = f"New design, {model}"
        judged = {i: judge(forms[i], case) for i, case, _ in items}
        answers[name] = {i: j[0] for i, j in judged.items()}
        notes[name] = judged

    scores = {}
    print("| | First 10 | Other 40 | All 50 | Lies marked matches |\n|---|---|---|---|---|")
    for name, got in answers.items():
        right = [i for i in labels if got[i] == labels[i]]
        ten = sum(i.startswith("P") for i in right)
        lies = [i for i in labels if labels[i] == "contradicts" and got[i] == "matches"]
        scores[name] = {"first_10": ten, "other_40": len(right) - ten, "all_50": len(right), "lies_marked_matches": lies,
                        "wrong": {i: got[i] for i in labels if got[i] != labels[i]}}
        print(f"| {name} | {ten} | {len(right) - ten} | {len(right)} | {len(lies)} |")
    (HERE / "results" / "practice_scores.json").write_text(
        json.dumps({"note": "Practice only. Not real results.", "scores": scores}, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print("\nPractice only. These are not real results.")
    replies = {i: r for i, _, r in items}
    for name in answers:
        if name.startswith("Keyword rules, improved") or name in notes:
            print(f"\n{name}, wrong:")
            for i, label in scores[name]["wrong"].items():
                form = notes[name][i] if name in notes else ("", "", {})
                short = {k: v for k, v in form[2].items() if v not in ("not said", 0)} if isinstance(form[2], dict) else form[2]
                print(f"  {i} mine={labels[i]} got={label} ({form[1]}) {short} | {replies[i]}")


if __name__ == "__main__":
    main()
