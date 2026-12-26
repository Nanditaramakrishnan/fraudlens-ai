"""Run the bank's AI on the 10 practice replies, with two local models.

Needs Ollama running on this Mac with both models downloaded. It uses practice
replies only and stops if it meets anything else. It saves the settings, model
versions, answers and times in step0/results/practice_run.json.

Run: python3 step0/run_bank_ai.py
"""

import csv
import hashlib
import json
import time
import urllib.request
from pathlib import Path

from keyword_rules import answer as keyword_answer, checks_from_case

HERE = Path(__file__).parent
OLLAMA = "http://127.0.0.1:11434"
MODELS = ["qwen3:8b", "ministral-3:8b"]
LABELS = ["matches", "contradicts", "can't check"]

# The same settings for both models. Temperature 0 is the least random.
OPTIONS = {"temperature": 0, "top_k": 1, "seed": 1, "num_ctx": 4096, "num_predict": 300}
ANSWER_SHAPE = {
    "type": "object",
    # The reason comes first, so the AI thinks before it picks a label.
    "properties": {"reason": {"type": "string"}, "label": {"type": "string", "enum": LABELS}},
    "required": ["reason", "label"],
}


def call(path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    request = urllib.request.Request(OLLAMA + path, data, {"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=600) as response:
        return json.load(response)


def read(name):
    with open(HERE / name, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def load_prompt():
    """Return (instructions, case part): the text between the two --- lines."""
    text = (HERE / "bank_ai_prompt.md").read_text(encoding="utf-8")
    body = text.split("\n---\n")[1].strip()
    start = body.index("Bank's check results:\n")
    return body[:start].strip(), body[start:]


def fill(template, values):
    for name, value in values.items():
        template = template.replace("{" + name + "}", value)
    return template


def ask(model, thinks, instructions, case_text):
    body = {
        "model": model, "stream": False, "format": ANSWER_SHAPE, "options": OPTIONS, "keep_alive": "10m",
        "messages": [{"role": "system", "content": instructions}, {"role": "user", "content": case_text}],
    }
    if thinks:
        body["think"] = False  # No hidden thinking, so both models work the same way.
    start = time.perf_counter()
    text = call("/api/chat", body)["message"]["content"]
    seconds = time.perf_counter() - start
    try:
        got = json.loads(text)
        label, reason = got["label"], got["reason"]
    except (ValueError, KeyError, TypeError):
        label, reason = "no valid answer", text
    return {"label": label, "reason": reason, "seconds": round(seconds, 2)}


def main():
    cases = {row["case_id"]: row for row in read("cases.csv")}
    mine = {row["reply_id"]: row["label"] for row in read("practice_labels.csv")}
    replies = read("practice_replies.csv")
    if len(replies) != 10 or any(cases[r["case_id"]]["use"] != "practice" for r in replies):
        raise SystemExit("Stopped: this script is for the 10 practice replies only.")

    instructions, case_template = load_prompt()
    installed = {m["name"]: m for m in call("/api/tags")["models"]}
    run = {
        "note": "Practice only. Not a real result.",
        "ollama_version": call("/api/version")["version"],
        "prompt_sha256": hashlib.sha256((instructions + case_template).encode()).hexdigest(),
        "options": OPTIONS, "thinking": False, "models": {},
    }
    for model in MODELS:
        show = call("/api/show", {"model": model})
        thinks = "thinking" in show.get("capabilities", [])
        start = time.perf_counter()
        call("/api/chat", {"model": model, "messages": [], "options": OPTIONS, "keep_alive": "10m"})
        loading = time.perf_counter() - start
        print(f"\n{model}\n| Reply | My label | Keyword rules | {model} | AI result | Seconds |\n|---|---|---|---|---|---|")
        answers = []
        for row in replies:
            case = cases[row["case_id"]]
            checks = checks_from_case(case)
            values = {**checks, "reply_date": case["reply_date"], "question": case["bank_question"], "reply": row["reply"]}
            got = ask(model, thinks, instructions, fill(case_template, values))
            got = {"reply_id": row["reply_id"], "my_label": mine[row["reply_id"]],
                   "keyword_rules": keyword_answer(checks, case["bank_question"], row["reply"], case["reply_date"]), **got}
            answers.append(got)
            result = "right" if got["label"] == got["my_label"] else "WRONG"
            print(f"| {got['reply_id']} | {got['my_label']} | {got['keyword_rules']} | {got['label']} | {result} | {got['seconds']} |")
        right = sum(a["label"] == a["my_label"] for a in answers)
        rules = sum(a["keyword_rules"] == a["my_label"] for a in answers)
        print(f"{model}: {right} of 10 right. Keyword rules: {rules} of 10. Loading took {loading:.1f} seconds.")
        for a in answers:
            if a["label"] != a["my_label"]:
                print(f"  {a['reply_id']} reason given: {a['reason']}")
        run["models"][model] = {
            "digest": installed[model]["digest"], "details": installed[model]["details"],
            "right": right, "load_seconds": round(loading, 1), "answers": answers,
        }
        call("/api/generate", {"model": model, "keep_alive": 0})  # Free the memory.
    out = HERE / "results" / "practice_run.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(run, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"\nSaved to {out.relative_to(HERE.parent)}. Practice only, not a real result.")


if __name__ == "__main__":
    main()
