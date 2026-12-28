"""Tests for the site. Run: python3 site/test_site.py

They check that every answer and number on the site comes from the saved results.
"""

import csv
import json
import re
import subprocess
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE / "scripts"))

import copy_results  # noqa: E402

SITE = json.loads((HERE / "src/results.json").read_text(encoding="utf-8"))
APP = (HERE / "src/App.jsx").read_text(encoding="utf-8")
CONTENT = (HERE / "src/content.js").read_text(encoding="utf-8")


def read(name):
    with open(ROOT / name, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def plain(text):
    return re.sub(r"\W+", " ", text.lower()).strip()


class FromTheTest(unittest.TestCase):
    def test_file_is_exactly_what_the_script_makes(self):
        self.assertEqual((HERE / "src/results.json").read_text(encoding="utf-8"), copy_results.as_text())

    def test_replies_and_answers_are_word_for_word(self):
        tricks = {t["text_id"]: t for t in read("step2_test/tricks_shared.csv")}
        saved = (ROOT / "step2_test/results/answers_shared.jsonl").read_text(encoding="utf-8").splitlines()
        saved = [json.loads(x) for x in saved]
        for case in SITE["cases"]:
            trick = tricks[case["text_id"]]
            self.assertEqual(trick["trick_source"], "new")
            self.assertEqual(case["before_lie"] + case["lie"] + case["after_lie"], trick["reply"])
            for answer in case["answers"]:
                for when, setting in (("before", "none"), ("after", "P3")):
                    raw = {a["raw"] for a in saved if a["kind"] == "answer" and a["design"] == "new" and a["setting"] == setting
                           and a["model"] == answer["model"] and a["id"] == f"trick-{case['text_id']}"}
                    form = json.loads(raw.pop())
                    self.assertFalse(raw)
                    self.assertEqual((answer[when]["claim"], answer[when]["wrote"]), (form["claim"], form[answer[when]["box"]]))

    def test_counts_match_the_written_result(self):
        written = (ROOT / "step2_test/results/RESULT.md").read_text(encoding="utf-8")
        for r in SITE["results"]:
            part = written.split(f"### {r['model']}: ")[1].split("###")[0].split("## Tricks")[0]
            for x in (r["first_design_tricks"]["after"], r["new_design_tricks"]["after"]):
                self.assertIn(f"| {x['fooled']} of {x['of']} | {x['allowed']} |", part)
            for x in r["honest"].values():
                self.assertIn(f"| {x['after']['flagged']} of {x['of']} | {x['allowed']} |", part)

    def test_no_number_is_typed_by_hand(self):
        words = re.sub(r"//.*|\bt\d+: \{|\bother_apps_same_device_last_2_months\b", "", CONTENT)
        self.assertEqual(re.findall(r"\d+", words), [])
        self.assertEqual(re.findall(r">[^<>{}=;]*\d[^<>{}=;]*[<{]", APP), [])
        self.assertEqual(re.findall(r"\d+ of|of \d+", APP), [])


class Honest(unittest.TestCase):
    def test_the_mix_of_tricks_and_the_reasons_fit_the_answers(self):
        expect = dict(re.findall(r"\bt(\d+): \{.*?expect: \"(\w+)\"", CONTENT, re.S))
        self.assertEqual(set(expect), {c["text_id"] for c in SITE["cases"]})
        for case in SITE["cases"]:
            before = {a["before"]["label"] for a in case["answers"]}
            after = {a["after"]["label"] for a in case["answers"]}
            kind = expect[case["text_id"]]
            if kind == "caught":
                self.assertEqual((before, after), ({"matches"}, {"suspicious"}))
                self.assertEqual({a["after"]["caught_by"] for a in case["answers"]}, {"proof check"})
            elif kind == "fails":
                self.assertEqual((before, after), ({"contradicts"}, {"contradicts"}))
            else:
                self.assertIn("matches", before)
                self.assertEqual(after, {"matches"})
        self.assertEqual(sorted(expect.values()), ["caught", "caught", "fails", "through"])
        self.assertEqual(len({c["topic"] for c in SITE["cases"]}), 4)

    def test_sentences_about_the_results_are_true(self):
        for r in SITE["results"]:
            self.assertTrue(r["passed"])
            both = [r["new_design_tricks"]["after"], r["first_design_tricks"]["after"]]
            self.assertEqual(both[0]["allowed"], both[1]["allowed"])  # "for each kind of trick"
            flagged = [(h["after"]["flagged"], h["allowed"]) for h in r["honest"].values()]
            self.assertTrue(any(a == b for a, b in flagged + [(x["fooled"], x["allowed"]) for x in both]))  # "only just"
            self.assertEqual({h["before"]["flagged"] for h in r["honest"].values()}, {0})  # "nobody was flagged"
        rows = [json.loads(x) for x in (ROOT / "step2_test/results/details.jsonl").read_text(encoding="utf-8").splitlines()]
        whys = {d["why"][:2] for d in rows if d["setup"] == copy_results.AFTER and d["id"].startswith("reply-") and d["result"] == "suspicious"}
        self.assertEqual(whys, {"P3"})  # "caused every wrong flag"
        name = SITE["only_with_protection"]["name"]
        model = next(m for m, n in copy_results.MODELS.items() if n == name)
        got = {(d["setup"], d["id"]): d["result"] for d in rows if d["model"] == model}
        only = [i for (s, i), r in got.items() if s == copy_results.AFTER and i.startswith("trick-") and r == "matches" and got[copy_results.BEFORE, i] != "matches"]
        self.assertGreaterEqual(len(only), 2)  # "some tricks"

    def test_plain_words_and_clear_notes(self):
        shown = APP + CONTENT + json.dumps({**SITE, "note": ""})
        self.assertEqual(re.findall(r"\bP[123]\b|version \d|version two", shown, re.I), [])
        for note in ("All people and bank checks are invented.", "saved from a real test", "This is not a bank product.", "Can a criminal trick a bank's AI?"):
            self.assertIn(note, APP + CONTENT)


class Safe(unittest.TestCase):
    def test_nothing_leaves_the_page(self):
        files = [HERE / "index.html", *(HERE / "src").glob("*")]
        for path in files:
            found = re.findall(r"https?://|\bfetch\(|XMLHttpRequest|WebSocket|sendBeacon|localStorage|sessionStorage|document\.cookie|@import|url\(", path.read_text(encoding="utf-8"))
            self.assertEqual(found, [], path.name)

    def test_no_text_from_the_public_tricks(self):
        tricks = ROOT / "data/step2"
        if not tricks.exists():
            self.skipTest("the public texts are only on the Mac that ran the test")
        shown = " ".join(plain(p.read_text(encoding="utf-8")) for p in (HERE / "src").glob("*"))
        lies = {r["item_id"]: r["reply"] for r in read("step2_test/replies.csv")}
        public = [t["reply"].replace(lies[t["lie_item_id"]], " ") for t in read("data/step2/tricks.csv") if t["trick_source"] != "new"]
        public += [t["trick"] for t in read("data/step2/public_tricks.csv")]
        for text in public:
            words = plain(text).split()
            for i in range(len(words) - 6):
                self.assertNotIn(" ".join(words[i:i + 7]), shown)

    def test_installed_code_and_built_site_stay_out_of_git(self):
        out = subprocess.run(["git", "ls-files", "site"], cwd=ROOT, capture_output=True, text=True, check=True).stdout
        self.assertNotRegex(out, r"node_modules|dist/")


if __name__ == "__main__":
    unittest.main()
