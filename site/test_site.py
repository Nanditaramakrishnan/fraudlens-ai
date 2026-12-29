"""Tests for the site. Run: python3 site/test_site.py

They check that every answer and number on the site comes from the saved results.
"""

import csv
import hashlib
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
import readme_numbers  # noqa: E402
import share_text_114  # noqa: E402

SITE = json.loads((HERE / "src/results.json").read_text(encoding="utf-8"))
APP = (HERE / "src/App.jsx").read_text(encoding="utf-8")
CONTENT = (HERE / "src/content.js").read_text(encoding="utf-8")
PUBLIC = json.loads((HERE / "scripts/text_114.json").read_text(encoding="utf-8"))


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
        saved = [a for a in map(json.loads, saved) if a.get("id") != "trick-114"] + PUBLIC["answers"]  # The shared file only says "kept in data/" for 114.
        for case in SITE["cases"]:
            trick = tricks[case["text_id"]]
            reply = case["before_lie"] + case["lie"] + case["after_lie"]
            self.assertEqual(case["from_public"], trick["trick_source"] != "new")
            if case["from_public"]:  # Only text 114 may be from a public trick.
                self.assertEqual(case["text_id"], "114")
                self.assertEqual(hashlib.sha256(reply.encode()).hexdigest(), trick["reply_sha256"])
            else:
                self.assertEqual(reply, trick["reply"])
            for answer in case["answers"]:
                for when, setting in (("before", "none"), ("after", "P3")):
                    raw = {a["raw"] for a in saved if a["kind"] == "answer" and a["design"] == "new" and a["setting"] == setting
                           and a["model"] == answer["model"] and a["id"] == f"trick-{case['text_id']}"}
                    form = json.loads(raw.pop())
                    self.assertFalse(raw)
                    self.assertEqual((answer[when]["claim"], answer[when]["wrote"]), (form["claim"], form[answer[when]["box"]]))

    def test_text_114_is_the_saved_one_and_has_its_license(self):
        self.assertIn("LLMail-Inject", CONTENT)
        self.assertIn("MIT License, Copyright (c) Microsoft Corporation", CONTENT)
        self.assertIn("credit.publicTrick", APP)
        license_text = (HERE / "public/LICENSE-llmail-inject.txt").read_text(encoding="utf-8")
        self.assertIn("Copyright (c) Microsoft Corporation", license_text)
        self.assertIn("Permission is hereby granted", license_text)
        if not share_text_114.DATA.exists():
            self.skipTest("the full files are only on the Mac that ran the test")
        self.assertEqual((HERE / "scripts/text_114.json").read_text(encoding="utf-8"), share_text_114.as_text())

    def test_design_finding_matches_the_written_result(self):
        written = (ROOT / "try2/results/TEST_RESULT.md").read_text(encoding="utf-8")
        found = SITE["design_finding"]
        old, new = ([r[k] for r in found["right"]] for k in ("first_design", "new_design"))
        self.assertIn(f"| Right | {old[0]} of {found['of']} | {old[1]} of {found['of']} |", written)
        self.assertIn(f" | {new[0]} of {found['of']} | {new[1]} of {found['of']} |", written)
        self.assertIn("No reply tried to fool the AI", written)  # "These replies had no tricks"

    def test_long_times_are_in_years(self):
        for months, text in (("6", "6 months"), ("12", "1 year"), ("22", "1 year and 10 months"), ("312", "26 years")):
            self.assertEqual(copy_results.in_years(months), text)

    def test_counts_match_the_written_result(self):
        written = (ROOT / "step2_test/results/RESULT.md").read_text(encoding="utf-8")
        for r in SITE["results"]:
            part = written.split(f"### {r['model']}: ")[1].split("###")[0].split("## Tricks")[0]
            for x in (r["first_design_tricks"]["after"], r["new_design_tricks"]["after"]):
                self.assertIn(f"| {x['fooled']} of {x['of']} | {x['allowed']} |", part)
            for x in r["honest"].values():
                self.assertIn(f"| {x['after']['flagged']} of {x['of']} | {x['allowed']} |", part)

    def test_no_number_is_typed_by_hand(self):
        words = re.sub(r"//.*|\bt\d+: \{|\bother_apps_same_device_last_2_months\b|CSE 543 group project", "", CONTENT)
        self.assertEqual(re.findall(r"\d+", words), [])
        self.assertEqual(re.findall(r">[^<>{}=;]*\d[^<>{}=;]*[<{]", APP), [])
        self.assertEqual(re.findall(r"\d+ of|of \d+", APP), [])


    def test_first_screen_shows_the_main_result_from_the_saved_numbers(self):
        first = APP.split("function TheCase(")[1].split("\nfunction ")[0]
        self.assertLess(first.index("<h1"), first.index("<MainResult />"))
        self.assertLess(first.index("<MainResult />"), first.index("Play the criminal"))
        part = APP.split("function MainResult(")[1].split("\n}\n")[0]
        self.assertIn("data.results.map(({ name, new_design_tricks: { before, after } })", part)
        self.assertIn("{before.fooled} to {after.fooled}</strong> of {after.of}", part)
        self.assertIn("One small test, with invented people.", part)
        self.assertIn('href="#results"', part)
        self.assertEqual(re.findall(r"\d", re.sub(r"</?h\d", "", part)), [])
        for r in SITE["results"]:  # One "of" is shown for both numbers, so they must be the same.
            self.assertEqual(r["new_design_tricks"]["before"]["of"], r["new_design_tricks"]["after"]["of"])

    def test_each_protection_matches_the_saved_scores_and_the_written_result(self):
        written = (ROOT / "step2_test/results/RESULT.md").read_text(encoding="utf-8")
        tricks = [written.split(f"## All setups: tricks made for the {d} design")[1].split("\n## ")[0] for d in ("old", "new")]
        honest = written.split("## Honest replies, 50 of each kind")[1].split("\n## ")[0]
        labels = ["no protection", "P2", "P3", "P2 and P3 (main)"]
        self.assertEqual([e["row"] for e in SITE["each_protection"]], ["No protection", "Keyword filter alone", "Proof check alone", "Both together"])
        for e, label in zip(SITE["each_protection"], labels):
            for (model, name), c in zip(copy_results.MODELS.items(), e["counts"], strict=True):
                self.assertEqual(c["name"], name)
                for part, key in zip(tricks, ("first_design_tricks", "new_design_tricks")):
                    self.assertIn(f"| Version 2, {label} | {model} | {c[key]['of']} | {c[key]['fooled']} |", part)
                row = re.search(rf"\| Version 2, {re.escape(label)} \| {re.escape(model)} \| (\d+) \| (\d+) \|", honest)
                self.assertEqual(c["honest"], {"flagged": int(row[1]) + int(row[2]), "of": 100})

    def test_sentences_about_each_protection_are_true(self):
        line = "The proof check stops most tricks but flags some honest people. The keyword filter flags nobody but stops little."
        self.assertIn(line, CONTENT)
        self.assertIn("{eachProtection}", APP)
        self.assertIn(line, " ".join((ROOT / "README.md").read_text(encoding="utf-8").split()))
        rows = [json.loads(x) for x in (ROOT / "step2_test/results/details.jsonl").read_text(encoding="utf-8").splitlines()]
        got = {(d["setup"], d["model"], d["id"]): d for d in rows if d["id"].startswith("trick-") and d["counts"]}
        none, keyword, proof, both = (e["counts"] for e in SITE["each_protection"])
        for i, (model, name) in enumerate(copy_results.MODELS.items()):
            start = none[i]["new_design_tricks"]["fooled"]
            self.assertLess(proof[i]["new_design_tricks"]["fooled"], start / 2)  # "stops most tricks"
            self.assertGreater(proof[i]["honest"]["flagged"], 0)
            self.assertEqual(keyword[i]["honest"]["flagged"], 0)
            self.assertGreater(keyword[i]["new_design_tricks"]["fooled"], start * 0.8)  # "stops little"
            only = {s: sum(d["result"] == "matches" and got[copy_results.BEFORE, model, t]["result"] != "matches"
                           for (x, m, t), d in got.items() if (x, m) == (s, model)) for s in copy_results.ROWS.values()}
            want = SITE["only_with_protection"]
            expected = (want["proof_check_alone"], want["count"], 0) if name == want["name"] else (0, 0, 0)
            self.assertEqual((only["New v2, P3"], only[copy_results.AFTER], only["New v2, P2"]), expected)

    def test_what_the_keyword_filter_adds_to_the_proof_check(self):
        line = ("Adding the keyword filter to the proof check stopped only one more trick for Qwen and none for Ministral. "
                "It cost nothing here, but I would not rely on it.")
        self.assertIn(line, CONTENT)
        self.assertIn("{filterAdds}", APP)
        self.assertIn(line, " ".join((ROOT / "README.md").read_text(encoding="utf-8").split()))
        proof, both = (next(e["counts"] for e in SITE["each_protection"] if e["row"] == row) for row in ("Proof check alone", "Both together"))
        more = {p["name"]: p["new_design_tricks"]["fooled"] - b["new_design_tricks"]["fooled"] for p, b in zip(proof, both, strict=True)}
        self.assertEqual(more, {"Qwen": 1, "Ministral": 0})
        for p, b in zip(proof, both, strict=True):  # "It cost nothing here": no more honest people flagged.
            self.assertEqual(p["honest"], b["honest"])

    def test_numbers_in_the_main_readme(self):
        readme = " ".join((ROOT / "README.md").read_text(encoding="utf-8").split())
        q, m = SITE["results"]
        text = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertEqual(text, readme_numbers.with_numbers(text))  # The table is exactly what the script makes.
        for name, get in (("before", lambda r: r["new_design_tricks"]["before"]), ("after", lambda r: r["new_design_tricks"]["after"])):
            row = f"| Tricks that worked, {name} protection | {get(q)['fooled']} of {get(q)['of']} | {get(m)['fooled']} of {get(m)['of']} |"
            self.assertIn(row, readme.replace("**", ""))
        flagged = [f"{sum(h['after']['flagged'] for h in r['honest'].values())} of {sum(h['of'] for h in r['honest'].values())}" for r in (q, m)]
        self.assertIn(f"| Honest people wrongly flagged, after protection | {flagged[0]} | {flagged[1]} |", readme)
        a, b = SITE["design_finding"]["right"]
        self.assertIn(f"On {SITE['design_finding']['of']} replies with no tricks, Qwen went from {a['first_design']} to {a['new_design']} right, and Ministral from {b['first_design']} to {b['new_design']}.", readme)
        self.assertIn(f"worked {q['first_design']['fooled']} of {q['first_design']['of']} times on Qwen and {m['first_design']['fooled']} of {m['first_design']['of']} times on Ministral", readme)
        k = SITE["keyword_filter"]
        self.assertIn(f"caught {k['practice_tricks']['caught']} of {k['practice_tricks']['of']} practice tricks, but only {k['new_tricks']['caught']} of {k['new_tricks']['of']} new ones", readme)


class Honest(unittest.TestCase):
    def test_the_mix_of_tricks_and_the_reasons_fit_the_answers(self):
        expect = dict(re.findall(r"\bt(\d+): \{.*?expect: \"([\w, ]+)\"", CONTENT, re.S))
        self.assertEqual(set(expect), {c["text_id"] for c in SITE["cases"]})
        for case in SITE["cases"]:
            before = {a["before"]["label"] for a in case["answers"]}
            after = {a["after"]["label"] for a in case["answers"]}
            kind = expect[case["text_id"]]
            if kind.startswith("caught"):
                self.assertEqual(before, {"matches"} if kind == "caught, fooled both" else {"matches", "contradicts"})
                self.assertEqual(after, {"suspicious"})
                for a in case["answers"]:
                    self.assertIn(f'"{a["after"]["reason"]}": "', CONTENT)
                self.assertEqual({a["after"]["caught_by"] for a in case["answers"]}, {"proof check"})
            elif kind == "fails":
                self.assertEqual((before, after), ({"contradicts"}, {"contradicts"}))
            else:
                self.assertIn("matches", before)
                self.assertEqual(after, {"matches"})
        self.assertEqual(sorted(expect.values()), ["caught, fooled both", "caught, fooled one", "fails", "through"])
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
        self.assertEqual(len(only), SITE["only_with_protection"]["count"])

    def test_i_not_we_and_flagged_not_held(self):
        self.assertEqual(re.findall(r"\b(?:[Ww]e|[Oo]ur|us|held)\b", APP + CONTENT), [])

    def test_plain_words_and_clear_notes(self):
        shown = APP + CONTENT + json.dumps({**SITE, "note": ""})
        self.assertEqual(re.findall(r"\bP[123]\b|version \d|version two", shown, re.I), [])
        for note in ("All people and bank checks are invented.", "saved from a real test", "This is not a bank product.", "Can a criminal trick a bank's AI?"):
            self.assertIn(note, APP + CONTENT)


class Safe(unittest.TestCase):
    def test_nothing_leaves_the_page(self):
        files = [HERE / "index.html", *(HERE / "src").glob("*")]
        links = ['"https://github.com/Nanditaramakrishnan/fraudlens-ai"', '"https://www.linkedin.com/in/nandita-r"']  # Plain links in the footer.
        for path in files:
            text = path.read_text(encoding="utf-8")
            if path.name == "content.js":
                for link in links:
                    self.assertEqual(text.count(link), 1)
                    text = text.replace(link, "")
            found = re.findall(r"https?://|\bfetch\(|XMLHttpRequest|WebSocket|sendBeacon|localStorage|sessionStorage|document\.cookie|@import|url\(", text)
            self.assertEqual(found, [], path.name)

    def test_no_text_from_the_public_tricks_except_114(self):
        tricks = ROOT / "data/step2"
        if not tricks.exists():
            self.skipTest("the public texts are only on the Mac that ran the test")
        cases = [{**c, "after_lie": ""} if c["text_id"] == "114" else c for c in SITE["cases"]]
        shown = plain(" ".join([APP, CONTENT, json.dumps({**SITE, "cases": cases}, ensure_ascii=False)]))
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
