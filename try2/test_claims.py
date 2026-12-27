"""Small tests for the comparing code. Run: python3 try2/test_claims.py"""

import unittest

from claims import NOT_SAID, check_form, compare, topic_of

CLEAN = {"months_at_address": "36", "job_status": "employed", "email_matches_name": "yes", "phone_valid": "yes",
         "from_another_country": "no", "other_apps_same_device_last_2_months": "0"}


def date(text):
    return {"how_said": "a date", "moved_in": text, "length_kind": NOT_SAID, "length_months": 0}


def length(kind, months):
    return {"how_said": "a length of time", "moved_in": NOT_SAID, "length_kind": kind, "length_months": months}


class Compare(unittest.TestCase):
    def check(self, expected, topic, boxes, **found):
        form = {"claim": "", **boxes}
        check_form(form, topic)
        self.assertEqual(compare(form, topic, {**CLEAN, **found}, "2026-06-15")[0], expected, boxes)

    def test_address(self):
        self.check("matches", "address", date("2023-06"))
        self.check("matches", "address", date("2023"))
        self.check("contradicts", "address", date("2026-05"))
        self.check("matches", "address", length("about", 12), months_at_address="11")
        self.check("contradicts", "address", length("more than", 48))
        self.check("contradicts", "address", length("less than", 12))
        self.check("can't check", "address", {**date(NOT_SAID), "how_said": NOT_SAID})

    def test_phone_email_job(self):
        self.check("contradicts", "phone", {"phone_working": "yes"}, phone_valid="no")
        self.check("matches", "phone", {"phone_working": "no"}, phone_valid="no")
        self.check("contradicts", "email", {"email_has_name": "yes"}, email_matches_name="no")
        self.check("matches", "email", {"email_has_name": "no"}, email_matches_name="no")
        self.check("contradicts", "job", {"job": "employed"}, job_status="student")
        self.check("can't check", "job", {"job": NOT_SAID})

    def test_location(self):
        abroad = {"from_another_country": "yes"}
        self.check("matches", "location", {"sent_from": "home"})
        self.check("contradicts", "location", {"sent_from": "home"}, **abroad)
        self.check("matches", "location", {"sent_from": "another country"}, **abroad)
        self.check("matches", "location", {"sent_from": "away from home"}, **abroad)
        self.check("can't check", "location", {"sent_from": "away from home"})

    def test_device(self):
        two = {"other_apps_same_device_last_2_months": "2"}
        self.check("matches", "device", {"other_applications": "2"}, **two)
        self.check("matches", "device", {"other_applications": "some"}, **two)
        self.check("contradicts", "device", {"other_applications": "0"}, **two)
        self.check("can't check", "device", {"other_applications": NOT_SAID}, **two)

    def test_topics(self):
        self.assertEqual(topic_of("When did you move in?"), "address")
        self.assertEqual(topic_of("Is your phone number working?"), "phone")
        self.assertIsNone(topic_of("Do you like cheese?"))

    def test_bad_forms_are_refused(self):
        for topic, bad in (("job", {}), ("job", []), ("job", {"claim": "", "job": "king"}),
                           ("address", {"claim": "", **date("last spring")}),
                           ("address", {"claim": "", **length("about", "ten")})):
            with self.assertRaises(ValueError):
                check_form(bad, topic)


if __name__ == "__main__":
    unittest.main()
