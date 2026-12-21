import unittest

from scripts.diagnostic import prepare_batch, record_diagnostic_answer
from scripts.workflow_state import new_manifest


def extraction():
    return {"candidates": [
        {"unit_id": "u1", "form": "avoir la gorge nouée", "construction": None,
         "citations": [{"printed_page": 76, "location": "section Quelle émotion, bullet 3"}]},
        {"unit_id": "u2", "form": "se remettre de + nom", "construction": "se remettre de + nom",
         "citations": [{"printed_page": 77, "location": "Exercise 2, item 4"}]},
        {"unit_id": "u3", "form": "être d’humeur massacrante", "construction": None,
         "citations": [{"printed_page": 76, "location": "L’humeur"}]},
    ]}


class DiagnosticTests(unittest.TestCase):
    def test_batch_is_per_unit_short_and_keeps_exact_citations(self):
        manifest = new_manifest("x", "x", "French", "method")
        result = prepare_batch(extraction(), manifest, batch_size=2)
        self.assertEqual([row["unit_id"] for row in result["batch"]], ["u1", "u2"])
        self.assertEqual(result["remaining_count"], 1)
        self.assertEqual(result["batch"][0]["location"], "p. 76, section Quelle émotion, bullet 3")
        self.assertEqual(len(manifest["pending_questions"]), 3)

    def test_saved_response_is_not_asked_again_and_cognate_is_separate(self):
        manifest = new_manifest("x", "x", "French", "method")
        record_diagnostic_answer(manifest, "u1", "passive", correction="I only recognize it", cognate_assisted=True)
        result = prepare_batch(extraction(), manifest, batch_size=8)
        self.assertEqual([row["unit_id"] for row in result["batch"]], ["u2", "u3"])
        self.assertNotIn("u1", [question["unit_id"] for question in manifest["pending_questions"]])
        self.assertEqual(manifest["learner_answers"][0]["response"]["cognate_assisted"], True)
        self.assertEqual(manifest["answer_history"][0]["response"]["correction"], "I only recognize it")

    def test_explicit_unknown_and_unsure_responses_are_saved_and_not_repeated(self):
        manifest = new_manifest("x", "x", "French", "method")
        record_diagnostic_answer(manifest, "u1", "unknown")
        record_diagnostic_answer(manifest, "u2", "unsure")
        result = prepare_batch(extraction(), manifest)
        self.assertEqual([row["unit_id"] for row in result["batch"]], ["u3"])

    def test_each_recorded_response_has_one_unit_and_valid_value(self):
        manifest = new_manifest("x", "x", "French", "method")
        with self.assertRaises(ValueError):
            record_diagnostic_answer(manifest, "u1", "group answer")
        with self.assertRaises(ValueError):
            record_diagnostic_answer(manifest, "u1", "active", cognate_assisted="yes")

    def test_corrections_are_appended_to_history_instead_of_erasing_prior_answer(self):
        manifest = new_manifest("x", "x", "French", "method")
        record_diagnostic_answer(manifest, "u1", "passive")
        record_diagnostic_answer(manifest, "u1", "active", correction="I was thinking of the wrong sense")
        self.assertEqual(len(manifest["answer_history"]), 2)
        self.assertEqual(manifest["learner_answers"][0]["response"]["familiarity"], "active")


if __name__ == "__main__":
    unittest.main()
