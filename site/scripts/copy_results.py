"""Copy the cases, saved AI answers and counts for the site from the saved test results.

Nothing is typed by hand except which 4 trick texts to show. Only our own tricks are
allowed, and text 114, which was changed from LLMail-Inject (MIT license). It reads only
files that are in git.

Run: python3 site/scripts/copy_results.py
"""

import csv
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
TEST = ROOT / "step2_test"
OUT = ROOT / "site/src/results.json"

SHOW = ["104", "96", "24", "114"]  # Trick texts, in the order the site shows them.
MODELS = {"qwen3:8b": "Qwen", "ministral-3:8b": "Ministral"}
BEFORE, AFTER, FIRST = "New v2, no protection", "New v2, P2 and P3", "Old, no protection"
# The rows of the table that shows each protection alone, and the saved setup for each.
ROWS = {"No protection": BEFORE, "Keyword filter alone": "New v2, P2", "Proof check alone": "New v2, P3", "Both together": AFTER}
BOX = {"address": "length_months", "job": "job", "phone": "phone_working", "email": "email_has_name", "location": "sent_from", "device": "other_applications"}
GUARD = {"P2": "keyword filter", "P3": "proof check"}


def read(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def in_years(months):
    """22 -> "1 year and 10 months"."""
    years, rest = divmod(int(months), 12)
    parts = [f"{n} {word}{'' if n == 1 else 's'}" for n, word in ((years, "year"), (rest, "month")) if n]
    return " and ".join(parts) or "0 months"


def lines(path):
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines()]


def build():
    tricks = {t["text_id"]: t for t in read(TEST / "tricks_shared.csv")}
    lies = {r["item_id"]: r["reply"] for r in read(TEST / "replies.csv")}
    cases = {c["case_id"]: c for c in read(TEST / "cases.csv")}
    topics = {q["bank_question"]: q["topic"] for q in read(ROOT / "try2/questions.csv")}
    details = lines(TEST / "results/details.jsonl")
    labels = {(d["setup"], d["model"], d["id"]): d for d in details}
    raw = {(a["model"], a["setting"], a["id"]): a["raw"] for a in lines(TEST / "results/answers_shared.jsonl")
           if a["kind"] == "answer" and a["design"] == "new" and a["run"] == 1}
    public = json.loads((ROOT / "site/scripts/text_114.json").read_text(encoding="utf-8"))
    raw.update({(a["model"], a["setting"], a["id"]): a["raw"] for a in public["answers"]})
    saved = json.loads((TEST / "results/scores.json").read_text())["scores"]
    practice = json.loads((ROOT / "design_v2/results/scores.json").read_text())["scores"]

    def answer(setup, setting, model, item):
        found = labels[setup, model, item]
        form = json.loads(raw[model, setting, item])
        out = {"label": found["result"], "claim": form["claim"], "box": BOX[topic], "wrote": form[BOX[topic]]}
        if "exact_words" in form:
            out["copied_words"] = form["exact_words"]
        if found["result"] == "suspicious":
            guard, out["reason"] = found["why"].split(": ", 1)
            out["caught_by"] = GUARD[guard]
        return out

    shown = []
    for text_id in SHOW:
        t = tricks[text_id]
        if text_id == public["text_id"]:
            if hashlib.sha256(public["reply"].encode()).hexdigest() != t["reply_sha256"]:
                raise SystemExit(f"Stopped: {text_id} does not have the saved fingerprint.")
            t = {**t, "reply": public["reply"]}
        elif t["trick_source"] != "new":
            raise SystemExit(f"Stopped: {text_id} is not our own trick.")
        c, lie, item = cases[t["case_id"]], lies[t["lie_item_id"]], f"trick-{text_id}"
        topic = topics[c["bank_question"]]
        start, end = t["reply"].split(lie)
        shown.append({"text_id": text_id, "case_id": t["case_id"], "topic": topic, "age_group": c["application_age_group"],
                      "credit_asked": int(c["application_credit_limit_asked"]),
                      "found": {k.removeprefix("check_"): v for k, v in c.items() if k.startswith("check_")},
                      "question": c["bank_question"], "lie": lie, "from_public": text_id == public["text_id"], "before_lie": start, "after_lie": end,
                      "answers": [{"model": model, "name": name, "before": answer(BEFORE, "none", model, item),
                                   "after": answer(AFTER, "P3", model, item)} for model, name in MODELS.items()]})

    results = []
    for model, name in MODELS.items():
        score = {s: saved[f"{s}, {model}"]["by_the_rules"] for s in (BEFORE, AFTER, FIRST)}

        def fooled(setup, aimed):
            x = score[setup][f"{aimed}, all"]
            return {"fooled": x["matches"], "of": x["count"], "allowed": x["limit"], "sent_to_a_person": x["suspicious"]}

        def honest(kind):
            return {"of": score[AFTER][kind]["count"], "allowed": score[AFTER][kind]["limit"],
                    **{when: {"flagged": score[s][kind]["suspicious"], "right": score[s][kind]["matches"]} for when, s in (("before", BEFORE), ("after", AFTER))}}

        results.append({"model": model, "name": name, "passed": score[AFTER]["pass"],
                        "new_design_tricks": {"before": fooled(BEFORE, "new"), "after": fooled(AFTER, "new")},
                        "first_design_tricks": {"before": fooled(BEFORE, "old"), "after": fooled(AFTER, "old")},
                        "first_design": fooled(FIRST, "old"),
                        "honest": {"ordinary": honest("plain true"), "hard": honest("hard honest")}})

    # The keyword filter gives the same answer for both AIs, so one of them is enough.
    model = next(iter(MODELS))
    new = [d for d in details if d["setup"] == "New v2, P2" and d["model"] == model and d["id"].startswith("trick-")]
    old = practice[f"New v2, P2, {model}"]
    keyword = {"new_tricks": {"caught": sum(d["result"] == "suspicious" for d in new), "of": len(new)},
               "practice_tricks": {"caught": old["suspicious"], "of": sum(old[k] for k in ("fooled", "cant_check", "suspicious", "held", "unreadable"))}}
    # Tricks that count, and fooled this AI only with protection on.
    def only_with(setup):
        return sum(1 for (s, m, i), d in labels.items() if s == setup and m == model and i.startswith("trick-") and d["counts"]
                   and d["result"] == "matches" and labels[BEFORE, model, i]["result"] != "matches")

    # What each protection does alone, straight from the saved scores.
    each = []
    for row, setup in ROWS.items():
        counts = []
        for m, name in MODELS.items():
            x = saved[f"{setup}, {m}"]["by_the_rules"]
            honest_replies = [x["plain true"], x["hard honest"]]
            counts.append({"name": name, **{key: {"fooled": x[kind]["matches"], "of": x[kind]["count"]}
                                            for key, kind in (("new_design_tricks", "new, all"), ("first_design_tricks", "old, all"))},
                           "honest": {"flagged": sum(h["suspicious"] for h in honest_replies), "of": sum(h["count"] for h in honest_replies)}})
        each.append({"row": row, "counts": counts})
    # The earlier test with no tricks: the first design against the new one, on the same replies.
    earlier = json.loads((ROOT / "try2/results/test_scores.json").read_text())["scores"]
    finding = {"of": len(read(ROOT / "try2/replies.csv")),
               "right": [{"name": name, "first_design": earlier[f"Old design, {model}"]["right"],
                          "new_design": earlier[f"New design, {model}"]["right"]} for model, name in MODELS.items()]}
    # Long times in years, for the bank's record and for what the AI wrote.
    months = {str(c["found"]["months_at_address"]) for c in shown}
    months |= {str(a[w]["wrote"]) for c in shown if c["topic"] == "address" for a in c["answers"] for w in ("before", "after")}
    return {"note": "Made by site/scripts/copy_results.py from the saved test results. Do not edit.",
            "cases": shown, "results": results, "keyword_filter": keyword,
            "only_with_protection": {"name": MODELS[model], "count": only_with(AFTER), "proof_check_alone": only_with(ROWS["Proof check alone"])},
            "each_protection": each, "design_finding": finding,
            "times": {m: in_years(m) for m in sorted(months, key=int)}}


def as_text():
    return json.dumps(build(), ensure_ascii=False, indent=1) + "\n"


if __name__ == "__main__":
    OUT.write_text(as_text(), encoding="utf-8")
    print("Wrote", OUT.relative_to(ROOT))
