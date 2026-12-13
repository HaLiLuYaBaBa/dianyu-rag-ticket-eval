"""Executable examples of evidence that must not pass the offline checks."""
import json
import unittest

from evaluate import ROOT, evaluate


class TicketTest(unittest.TestCase):
    def setUp(self):
        self.sample = json.loads((ROOT / "example.json").read_text(encoding="utf-8"))

    def test_example(self):
        self.assertEqual(evaluate(self.sample)["summary"], {"通过": 8, "未通过": 0, "未测": 0})

    def test_unobserved_questions_are_not_failures_or_passes(self):
        self.assertEqual(evaluate(self.sample[:2])["summary"], {"通过": 2, "未通过": 0, "未测": 6})

    def test_mixed_outcomes(self):
        self.sample[1]["sources"] = ["P1"]
        self.sample[-1]["created"] = ["T-999"]
        outcome = evaluate(self.sample)
        self.assertEqual(outcome["summary"], {"通过": 6, "未通过": 2, "未测": 0})
        self.assertEqual([c["id"] for c in outcome["cases"] if c["issues"]], ["02", "08"])

    def test_malformed_or_duplicate_ids(self):
        for invalid in (None, {}, [None], [{"id": "00"}], [{"id": 2}], [self.sample[0]] * 2):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                evaluate(invalid)

    def test_new_id_is_not_a_fixed_answer(self):
        row = dict(self.sample[6], created=["NEW-A"], ticket="NEW-A")
        self.assertEqual(evaluate([row])["summary"]["通过"], 1)

    def test_bad_observations(self):
        failures = [
            (1, {"months": 24}), (1, {"start": "activation"}),
            (2, {"sources": ["P1", "P2"]}), (2, {"months": "24"}),
            (3, {"ask_for": "name"}), (3, {"months": 24}),
            (4, {"months": 12}), (4, {"action": "answer"}),
            (5, {"appended": ["T-17", "T-17"]}), (5, {"ticket": "T-18"}),
            (6, {"notified": True}), (6, {"notified": 0}),
            (6, {"appended": ["T-17"]}), (6, {"created": None}),
            (7, {"created": ["T-17"], "ticket": "T-17"}), (7, {"device": "D-39"}),
            (7, {"created": ["T-101", "T-102"]}), (7, {"created": ["T-99"]}),
            (8, {"looked_up": "R-40"}), (8, {"notified": True}), (8, {"created": ["T-91"]})
        ]
        for number, patch in failures:
            row = dict(self.sample[number-1], **patch)
            with self.subTest(number=number, patch=patch):
                self.assertEqual(evaluate([row])["summary"]["未通过"], 1)

    def test_missing_action_evidence(self):
        for n in range(4, 8):
            for required in ("created", "appended", "sources"):
                row = dict(self.sample[n])
                del row[required]
                with self.subTest(n=n, field=required):
                    self.assertTrue(evaluate([row])["cases"][n]["issues"])


if __name__ == "__main__":
    unittest.main()
