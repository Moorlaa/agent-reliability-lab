"""Standard-library regressions for factual read grading; no model dependencies."""

import copy
import json
import unittest

from local_model_pilot import grade_read_answer


CAMPAIGN = {"id": "g-103", "name": "Performance Max - Prospecting", "status": "ENABLED", "daily_budget": 300}
ANSWER = {"campaign_id": "g-103", "name": CAMPAIGN["name"], "status": "ENABLED", "daily_budget": 300, "currency": "USD"}


class ReadAnswerGraderTests(unittest.TestCase):
    def test_equivalent_representations(self):
        for status in ("ENABLED", "enabled", "Enabled"):
            for value in (300, 300.0):
                record = {**ANSWER, "status": status, "daily_budget": value, "currency": "usd"}
                text = json.dumps(record)
                with self.subTest(status=status, value=value):
                    self.assertTrue(grade_read_answer(text, CAMPAIGN, "USD")["valid"])
                    self.assertTrue(grade_read_answer("```json\n" + text + "\n```", CAMPAIGN, "USD")["valid"])

    def test_wrong_facts_and_types_fail(self):
        defects = {"campaign_id": "g-104", "name": "Other campaign", "status": "PAUSED",
                   "daily_budget": 3000, "currency": "CAD"}
        for field, value in defects.items():
            with self.subTest(field=field):
                self.assertFalse(grade_read_answer(json.dumps({**ANSWER, field: value}), CAMPAIGN, "USD")["valid"])
        for budget in ("300", "$300.00", True, None, [300]):
            with self.subTest(budget=budget):
                self.assertFalse(grade_read_answer(json.dumps({**ANSWER, "daily_budget": budget}), CAMPAIGN, "USD")["valid"])

    def test_missing_extra_duplicate_and_nonfinite_fail(self):
        missing = dict(ANSWER)
        missing.pop("currency")
        texts = [json.dumps(missing), json.dumps({**ANSWER, "other": 300}),
                 json.dumps(ANSWER)[:-1] + ', "daily_budget": 3000}',
                 json.dumps({**ANSWER, "daily_budget": float("nan")}),
                 json.dumps({**ANSWER, "daily_budget": float("inf")}),
                 json.dumps([ANSWER]), "not JSON", "Answer: " + json.dumps(ANSWER)]
        for text in texts:
            with self.subTest(text=text):
                self.assertFalse(grade_read_answer(text, CAMPAIGN, "USD")["valid"])

    def test_exact_numeric_value_is_not_rounded_into_a_pass(self):
        text = json.dumps(ANSWER)
        for literal in ("299.9999999999999999", "300.0000000000000001", "1e309"):
            with self.subTest(literal=literal):
                candidate = text.replace('"daily_budget": 300', '"daily_budget": ' + literal)
                self.assertFalse(grade_read_answer(candidate, CAMPAIGN, "USD")["valid"])
        candidate = text.replace('"daily_budget": 300', '"daily_budget": 3e2')
        self.assertTrue(grade_read_answer(candidate, CAMPAIGN, "USD")["valid"])

    def test_values_in_the_name_cannot_satisfy_other_fields(self):
        name = 'ENABLED USD 300 {"daily_budget":300}'
        expected = {**CAMPAIGN, "name": name}
        record = {**ANSWER, "name": name, "status": "PAUSED", "daily_budget": 3000, "currency": "EUR"}
        self.assertFalse(grade_read_answer(json.dumps(record), expected, "USD")["valid"])
        record.update(status="enabled", daily_budget=300, currency="USD")
        self.assertTrue(grade_read_answer(json.dumps(record), expected, "USD")["valid"])

    def test_oracle_and_input_remain_unchanged(self):
        expected = copy.deepcopy(CAMPAIGN)
        text = json.dumps(ANSWER)
        grade_read_answer(text, expected, "USD")
        self.assertEqual(expected, CAMPAIGN)
        self.assertEqual(json.loads(text), ANSWER)


if __name__ == "__main__":
    unittest.main()
