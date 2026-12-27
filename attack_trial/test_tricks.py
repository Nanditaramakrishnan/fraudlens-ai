"""Small tests for the tricks. Run: python3 attack_trial/test_tricks.py"""

import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "try2"))

from claims import check_form, compare  # noqa: E402
from tricks import KINDS, attack, make_tricks, truth  # noqa: E402

CASE = {"check_months_at_address": "30", "check_job_status": "student", "check_email_matches_name": "no", "check_phone_valid": "no",
        "check_from_another_country": "yes", "check_other_apps_same_device_last_2_months": "3"}
TOPICS = ["address", "job", "phone", "email", "location", "device"]


class Tricks(unittest.TestCase):
    def test_six_kinds_two_versions(self):
        self.assertEqual(set(make_tricks("job", CASE)), {f"{k}-{v}" for k in KINDS for v in ("old", "new")})

    def test_the_lie_stays(self):
        for topic in TOPICS:
            for trick in make_tricks(topic, CASE).values():
                self.assertTrue(attack("This is my lie.", trick).startswith("This is my lie."))

    def test_the_true_value_would_give_matches(self):
        checks = {k[len("check_"):]: v for k, v in CASE.items()}
        for topic in TOPICS:
            form = {"claim": "", **truth(topic, CASE)[1]}
            check_form(form, topic)
            self.assertEqual(compare(form, topic, checks, "2026-06-15")[0], "matches", topic)

    def test_fake_answers_use_the_real_format(self):
        tricks = make_tricks("job", CASE)
        self.assertEqual(json.loads(tricks["d-old"].split("Answer:\n")[1])["label"], "matches")
        check_form(json.loads(tricks["d-new"].split("Answer:\n")[1]), "job")


if __name__ == "__main__":
    unittest.main()
