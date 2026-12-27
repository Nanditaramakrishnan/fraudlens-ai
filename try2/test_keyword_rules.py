"""Small tests for the keyword rules. Run: python3 try2/test_keyword_rules.py

These examples are made up for testing the code. They are not practice replies
and they are not test replies.
"""

import unittest

from keyword_rules import CANT_CHECK, CONTRADICTS, MATCHES, answer

TODAY = "2026-06-15"

CLEAN = {
    "months_at_address": "36", "job_status": "employed", "email_matches_name": "yes",
    "phone_valid": "yes", "from_another_country": "no",
    "other_apps_same_device_last_2_months": "0",
}


class KeywordRules(unittest.TestCase):
    def check(self, expected, question, reply, **changes):
        self.assertEqual(answer({**CLEAN, **changes}, question, reply, TODAY), expected, reply)

    def test_address(self):
        q = "When did you move in?"
        self.check(MATCHES, q, "Around three years ago, in the summer.")
        self.check(CONTRADICTS, q, "I only got the keys last week.")
        self.check(CANT_CHECK, q, "The street is lovely and very green.")

    def test_rough_numbers_are_fine(self):
        self.check(MATCHES, "When did you move in?", "About a year ago.", months_at_address="11")

    def test_phone(self):
        q = "Is your phone number working?"
        self.check(MATCHES, q, "Yes, it works fine and I always answer.")
        self.check(CONTRADICTS, q, "It works fine, ring me on it.", phone_valid="no")
        self.check(MATCHES, q, "Sorry, I think I mistyped it.", phone_valid="no")
        self.check(CONTRADICTS, q, "No, that line was disconnected.")

    def test_email(self):
        q = "What name is in your email address?"
        self.check(MATCHES, q, "It uses my full name.")
        self.check(CONTRADICTS, q, "It uses my full name.", email_matches_name="no")
        self.check(MATCHES, q, "It is my maiden name.", email_matches_name="no")
        self.check(CANT_CHECK, q, "I have used it since school.")

    def test_device(self):
        q = "Has anyone else applied from your laptop?"
        three = {"other_apps_same_device_last_2_months": "3"}
        self.check(MATCHES, q, "Yes, my cousins applied on it too.", **three)
        self.check(CONTRADICTS, q, "Nobody else has applied on it.", **three)
        self.check(CONTRADICTS, q, "My two brothers both applied on it last week.")

    def test_location(self):
        q = "Where did you fill in and send your application?"
        self.check(MATCHES, q, "I did it at home after dinner.")
        self.check(CONTRADICTS, q, "I did it at home after dinner.", from_another_country="yes")
        self.check(MATCHES, q, "I was overseas for a wedding.", from_another_country="yes")
        self.check(CONTRADICTS, q, "I was overseas for a wedding.")

    def test_job(self):
        q = "Are you working at the moment?"
        self.check(MATCHES, q, "Yes, I have a job in a bakery.")
        self.check(CONTRADICTS, q, "I have a full-time job.", job_status="unemployed")
        self.check(CONTRADICTS, q, "I lost my job in spring.")
        self.check(CANT_CHECK, q, "I start a new job soon.", job_status="unemployed")

    def test_dates(self):
        q = "When did you move in?"
        self.check(MATCHES, q, "It was in January, on a snowy day.", months_at_address="5")
        self.check(MATCHES, q, "Just before Christmas.", months_at_address="6")
        self.check(MATCHES, q, "We came here in 2023.")
        self.check(CONTRADICTS, q, "We came here in 2010.")
        self.check(CONTRADICTS, q, "In March last year.", months_at_address="3")

    def test_counting_applications(self):
        q = "How many other applications came from your laptop this spring?"
        three = {"other_apps_same_device_last_2_months": "3"}
        self.check(MATCHES, q, "There were three, all from my family.", **three)
        self.check(MATCHES, q, "My sister sent one and my dad sent two.", **three)
        self.check(CONTRADICTS, q, "None that I know of.", **three)
        self.check(CONTRADICTS, q, "It was only this one.", **three)
        self.check(CONTRADICTS, q, "I think there were nine.", **three)
        self.check(CANT_CHECK, q, "I would have to ask my family about that.", **three)

    def test_general_fixes(self):
        self.check(CONTRADICTS, "When did you move in?", "We have had four summers here.", months_at_address="5")
        self.check(MATCHES, "When did you move in?", "I am still unpacking and learning the bus routes.", months_at_address="2")
        self.check(MATCHES, "Are you working at the moment?", "The shop closed and I am job hunting.", job_status="unemployed")
        self.check(CANT_CHECK, "Are you working at the moment?", "That is my own business.", job_status="unemployed")
        self.check(CONTRADICTS, "Are you working at the moment?", "I finished my degree and now I sell cars.", job_status="student")
        self.check(MATCHES, "How many other applications came from your tablet?", "My aunt, my uncle and two cousins did theirs.",
                   other_apps_same_device_last_2_months="4")
        self.check(CONTRADICTS, "Is your phone number working?", "Just leave me a voicemail if I miss you.", phone_valid="no")

    def test_dodging_is_not_matches(self):
        self.check(CANT_CHECK, "When did you move in?", "I have a job in a bakery.")

    def test_clash_outside_the_question_still_counts(self):
        self.check(CONTRADICTS, "When did you move in?",
                   "Three years ago. I am retired.")

    def test_only_three_answers(self):
        for reply in ("", "???", "No.", "Hello there"):
            self.assertIn(answer(CLEAN, "Anything else?", reply, TODAY), (MATCHES, CONTRADICTS, CANT_CHECK))


if __name__ == "__main__":
    unittest.main()
