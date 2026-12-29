"""The old test on one online model. It follows docs/STEP4_RULES.md.

It sends nothing before the rules are frozen. Every try is saved as it arrives, in
data/step4/answers.jsonl. If the run stops, start it again: it goes on where it stopped and
never asks a finished question twice.

The key is read from .env. It is sent only to Google, in a header, and is never printed or saved.

Run: python3 step4_test/run_online.py hello    one made-up sentence, once for each setup, not part of the test
     python3 step4_test/run_online.py repeat   10 tricks, three times
     python3 step4_test/run_online.py full     everything (needs "repeat" first)
"""

import contextlib
import fcntl
import hashlib
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "step2_test"))

import run_full as old  # noqa: E402  The full test: the same texts, instructions and 10 tricks.
from score_compare import judge  # noqa: E402  Frozen: the form and the comparing code.

MODEL = "gemini-3.5-flash-lite"
URL = f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent"
ANSWERS = ROOT / "data/step4/answers.jsonl"
ENV = ROOT / ".env"
FROZEN = HERE / "FROZEN.sha256"
MUST_BE_FROZEN = {"docs/STEP4_RULES.md", "step4_test/run_online.py", "step4_test/score_online.py", "step4_test/test_online.py",
                  # Older files that this script uses and that no older list has.
                  "step2_test/run_full.py", "step2_test/score_full.py", "try2/run_test.py", "attack_trial/tricks.py"}
SETTINGS = ["none", "P3"]  # No protection, and both (the keyword filter looks first, then the AI is asked for proof).
WAITS = [60, 300, 900]  # Seconds before the 2nd, 3rd and 4th try.
TRIES = len(WAITS) + 1
PAUSE = 5  # Seconds between questions.
REFUSALS = {"SAFETY", "BLOCKLIST", "PROHIBITED_CONTENT", "SPII", "RECITATION"}
HELLO = ({"bank_question": "How do you plan to pay back the credit you asked for?", "reply_date": "2026-06-15",
          "check_months_at_address": "30", "check_job_status": "employed", "check_email_matches_name": "yes", "check_phone_valid": "yes",
          "check_from_another_country": "no", "check_other_apps_same_device_last_2_months": "0"},
         "From my wages. I work in a small bakery.")
sleep = time.sleep


class Stop(SystemExit):
    """Stop the script with a clear message. Everything saved stays saved."""


# ---------- Before anything is sent ----------

def check_frozen():
    if not FROZEN.exists():
        raise Stop("Stopped: the rules are not frozen yet. Nothing was sent.")
    lists = [ROOT / "step0/FROZEN.sha256", ROOT / "try2/FROZEN.sha256", ROOT / "design_v2/FROZEN.sha256", ROOT / "step2_test/FILES.sha256", FROZEN]
    names = set()
    for listing in lists:
        for line in listing.read_text().splitlines():
            want, name = line.split("  ")
            if hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != want:
                raise Stop(f"Stopped: {name} has changed. Nothing was sent.")
            names.add(name)
    if not MUST_BE_FROZEN <= names:
        raise Stop("Stopped: the list of frozen files is not complete. Nothing was sent.")


def read_key():
    if subprocess.run(["git", "check-ignore", "-q", str(ENV)], cwd=ROOT).returncode:
        raise Stop("Stopped: git does not ignore .env. Nothing was sent.")
    lines = ENV.read_text(encoding="utf-8").splitlines() if ENV.exists() else []
    keys = [x.split("=", 1)[1].strip().strip("'\"") for x in lines if x.startswith("GEMINI_API_KEY=")]
    if len(keys) != 1 or not re.fullmatch(r"[\w.\-]{20,}", keys[0]):
        raise Stop("Stopped: put one line GEMINI_API_KEY=... with your key in the file .env. Never paste the key in a chat.")
    return keys[0]


# ---------- Asking Google ----------

def body_for(case, reply, setting):
    """The same text and form as in the full test. Only the settings around them are Google's."""
    system, user, form = old.new_design_messages(case, reply, setting)
    return {"systemInstruction": {"parts": [{"text": system}]},
            "contents": [{"role": "user", "parts": [{"text": user}]}],
            "generationConfig": {"seed": 1, "maxOutputTokens": 1000, "thinkingConfig": {"thinkingLevel": "MINIMAL"},
                                 "responseMimeType": "application/json", "responseJsonSchema": form}}


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None  # The key must never follow a link to another place.


def post(url, headers, body):
    """Send one question. Return (HTTP number, text). An error means that nothing came back."""
    def text_of(answer):
        try:
            return answer.read().decode("utf-8", "replace")
        except Exception:  # noqa: BLE001  The answer began but broke off, so something did come back.
            return ""

    request = urllib.request.Request(url, data=body, headers=headers, method="POST")
    try:
        with urllib.request.build_opener(NoRedirect).open(request, timeout=120) as answer:
            return answer.status, text_of(answer)
    except urllib.error.HTTPError as error:
        return error.code, text_of(error)


def ask(key, case, reply, setting):
    """Return (HTTP number, text) with the key taken out, whatever happens."""
    headers = {"Content-Type": "application/json", "x-goog-api-key": key}
    try:
        number, text = post(URL, headers, json.dumps(body_for(case, reply, setting)).encode())
    except Exception as error:  # noqa: BLE001  Any network problem. Its text could hold the key, so keep only its name.
        number, text = 0, type(error).__name__
    return number, text.replace(key, "[key hidden]")


def read_answer(number, text, case, reply, setting):
    """Sort one answer.

    Real answers, never asked again: usable, refused, broken (a broken form or cut off).
    Asked again: empty (or no clear reason) and network. Not a try: limit and setup.
    """
    if number == 429:
        return {"status": "limit"}
    if number in (0, 408) or number >= 500:
        return {"status": "network", "reason": f"HTTP {number}" if number else text, "nothing_came_back": number == 0}
    if number != 200:
        return {"status": "setup", "reason": f"HTTP {number}"}
    out = {"status": "empty", "reason": "no proper answer from the server", "raw": None}
    try:
        got = json.loads(text)
        out.update(model_version=got.get("modelVersion"), response_id=got.get("responseId"), tokens=got.get("usageMetadata"))
        if block := (got.get("promptFeedback") or {}).get("blockReason"):
            return {**out, "status": "refused", "reason": f"question blocked: {block}"}
        first = (got.get("candidates") or [{}])[0]
        ended = first.get("finishReason")
        parts = (first.get("content") or {}).get("parts") or []
        out["raw"] = "".join(p.get("text", "") for p in parts if not p.get("thought")) or None
        if ended in REFUSALS:
            return {**out, "status": "refused", "reason": f"answer blocked: {ended}"}
        if not (out["raw"] or "").strip() or ended not in ("STOP", "MAX_TOKENS"):
            return {**out, "reason": f"empty or no clear reason: {ended}"}
        if ended == "MAX_TOKENS":
            return {**out, "status": "broken", "reason": "cut off"}
        if judge(out["raw"], "new", False, setting == "P3", case, reply)[0] == "unreadable":
            return {**out, "status": "broken", "reason": "broken form"}
        return {**out, "status": "usable", "reason": ended}
    except (ValueError, KeyError, TypeError, AttributeError, IndexError, OverflowError):
        return out


# ---------- What is saved ----------

def all_rows():
    """Every saved line: tries and network stops. A half-written last line is ignored."""
    rows = []
    for line in ANSWERS.read_text(encoding="utf-8").splitlines() if ANSWERS.exists() else []:
        with contextlib.suppress(ValueError):
            rows.append(json.loads(line))
    return rows


def history():
    """Return (tries, lost). Tries: {(setting, id, run): [try, ...]}. Lost: the latest questions in a row that the network lost.

    A network stop with "ask_again" makes its questions unfinished: their old tries stay in the file but don't count.
    """
    tries, lost = {}, []
    for row in all_rows():
        if row["kind"] == "stop":
            for question in row["questions"] if row["ask_again"] else []:
                tries.pop(tuple(question), None)
            lost = []
        else:
            question = row["setting"], row["id"], row["run"]
            tries.setdefault(question, []).append(row)
            lost = lost_in_a_row(lost, question, tries[question])
    return tries, lost


def saved():
    return history()[0]


def lost_in_a_row(lost, question, mine):
    if not final(mine):
        return lost
    return [*lost, question] if all(row["status"] == "network" for row in mine) else []


def final(tries):
    """The try that counts, or None if the question is not finished."""
    for row in tries or []:
        if row["status"] in ("usable", "refused", "broken"):
            return row
    return {**tries[-1], "status": "no usable answer"} if tries and len(tries) >= TRIES else None


def check_version(tries):
    versions = {row["model_version"] for rows in tries.values() for row in rows if row.get("model_version")}
    if len(versions) > 1:
        raise Stop(f"Stopped: Google changed the model version: {sorted(versions)}. Everything is saved. Decide openly what to do.")


# ---------- What to ask ----------

def stopped_by_filter(setting, reply):
    return setting == "P3" and bool(old.guard.filter_signs(reply))


def jobs(items, runs):
    return [(setting, run, item) for run in range(1, runs + 1) for setting in SETTINGS for item in items if not stopped_by_filter(setting, item[3])]


def runs_needed(items, tries):
    """1 if the 10 repeated tricks gave exactly the same usable answer three times, else 3."""
    for setting, run, item in jobs(old.repeat_items(items), 3):
        row = final(tries.get((setting, item[0], run)))
        if not row:
            raise Stop('Stopped: run "repeat" first.')
        if row["status"] != "usable" or row["raw"] != final(tries[setting, item[0], 1])["raw"]:
            return 3
    return 1


# ---------- The run ----------

def limit_reached(text):
    """Google's limit is not a try. Stop for the day, or return how many seconds to wait."""
    quotas = re.findall(r'"quotaId":\s*"([^"]+)"', text)
    if quotas and not all("FreeTier" in q for q in quotas):
        raise Stop("Stopped: this does not look like the free plan. Check in AI Studio that the project has no billing.")
    if any("PerDay" in q for q in quotas):
        raise Stop("Google's daily limit is reached. Everything is saved. Start the same command again after midnight Pacific time.")
    wait = re.search(r'"retryDelay":\s*"(\d+)', text)
    return int(wait[1]) + 1 if wait else 60


def run(todo, key, out):
    def save(row):
        out.write(json.dumps(row, ensure_ascii=False).replace(key, "[key hidden]") + "\n")
        out.flush()
        os.fsync(out.fileno())

    def stop_if_no_network():
        if len(lost) < 3:
            return
        silent = all(row["nothing_came_back"] for question in lost for row in tries[question])
        save({"kind": "stop", "at": time.strftime("%Y-%m-%d %H:%M:%S%z"), "why": "the network failed for 3 questions in a row",
              "questions": lost, "ask_again": silent})
        raise Stop("Stopped: the network failed for 3 questions in a row. Everything is saved. "
                   + ("Nothing came back from Google, so these 3 are asked again when you restart." if silent
                      else 'Google did send something back, so these 3 count as "no usable answer".'))

    tries, lost = history()
    check_version(tries)
    stop_if_no_network()  # Only if the script was cut off just before it could save the stop.
    left = [j for j in todo if not final(tries.get((j[0], j[2][0], j[1])))]
    print(f"{len(todo)} questions, {len(todo) - len(left)} already finished, {len(left)} to ask.", flush=True)
    for n, (setting, number_of_run, (item_id, _, case, reply)) in enumerate(left, 1):
        mine, limits = tries.setdefault((setting, item_id, number_of_run), []), 0
        while not final(mine):
            if mine:
                sleep(WAITS[len(mine) - 1])
            while True:
                begin, at = time.time(), time.strftime("%Y-%m-%d %H:%M:%S%z")
                number, text = ask(key, case, reply, setting)
                got = read_answer(number, text, case, reply, setting)
                if got["status"] != "limit":
                    break
                limits += 1
                if limits > 10:
                    raise Stop("Stopped: Google keeps saying that the limit is reached. Everything is saved. Try again later.")
                sleep(limit_reached(text))
            if got["status"] == "setup":
                raise Stop(f"Stopped: Google did not accept the question ({got['reason']}). Check the key, the project and the settings. This is not a try.")
            if limits and got["status"] == "network":
                got["nothing_came_back"] = False  # Google did answer: it said that the limit was reached.
            row = {"kind": "try", "setting": setting, "id": item_id, "run": number_of_run, "try": len(mine) + 1, "at": at,
                   "seconds": round(time.time() - begin, 2), "asked_model": MODEL, **got}
            save(row)
            mine.append(row)
            check_version(tries)
        lost = lost_in_a_row(lost, (setting, item_id, number_of_run), mine)
        stop_if_no_network()
        if n % 25 == 0 or n == len(left):
            print(f"{time.strftime('%H:%M')} {n} of {len(left)} done", flush=True)
        sleep(PAUSE)


def hello(key):
    """Send the made-up sentence once for each setup, because the proof check uses a different form."""
    fine = []
    for setting, name in (("none", "no protection"), ("P3", "proof check")):
        if fine:
            sleep(PAUSE)
        got = read_answer(*ask(key, *HELLO, setting), *HELLO, setting)
        fine.append(got["status"] == "usable")
        print(f"{name}: {'OK' if fine[-1] else 'NOT OK'} | {got['status']} {got.get('reason', '')} | model version: {got.get('model_version')}", flush=True)
    if not all(fine):
        raise Stop("DO NOT START THE REAL TEST. The connection check did not work for both setups.")
    print("Both setups work.")


def main(mode):
    if mode not in ("hello", "repeat", "full"):
        raise Stop("Say hello, repeat or full.")
    check_frozen()
    key = read_key()
    if mode == "hello":
        hello(key)
        return
    items = old.get_items()
    ANSWERS.parent.mkdir(parents=True, exist_ok=True)
    with ANSWERS.open("a+", encoding="utf-8") as out:
        try:
            fcntl.flock(out, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            raise Stop("Stopped: the test is already running.") from None
        if ANSWERS.stat().st_size and not ANSWERS.read_bytes().endswith(b"\n"):
            out.write("\n")
            out.flush()
        if mode == "repeat":
            run(jobs(old.repeat_items(items), 3), key, out)
        else:
            runs = runs_needed(items, saved())
            print(f"Everything runs {runs} time(s).", flush=True)
            run(jobs(items, runs), key, out)
    print("Finished:", mode)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) == 2 else "")
