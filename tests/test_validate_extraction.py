import copy
import json
import unittest
from pathlib import Path

from scripts.validate_extraction import validate


ROOT = Path(__file__).resolve().parents[1]


def inventory():
    return {
        "sources": [
            {"source_id": "src-a", "printed_page": 76, "printed_page_status": "visible", "inspection_status": "inspected"},
            {"source_id": "src-b", "printed_page": 77, "printed_page_status": "visible", "inspection_status": "inspected"},
        ]
    }


def extraction():
    return {
        "extraction_version": 1,
        "lesson_id": "fresh-lesson",
        "language": "French",
        "inventory_file": "inventory.json",
        "candidates": [
            {
                "unit_id": "unit-1", "form": "avoir la gorge nouée", "unit_type": "fixed_expression",
                "construction": None, "source_presence": "verified", "exercise_evidence": "lesson_context",
                "citations": [{"source_id": "src-a", "printed_page": 76, "location": "section Quelle émotion, bullet 3",
                               "evidence_kind": "lesson_example", "observed_text": "j’avais la gorge nouée"}],
            }
        ],
        "suggestions": [{"suggestion_id": "sug-1", "kind": "gloss", "content": "to be choked up",
                         "provenance": {"type": "model_suggestion", "rationale": "Draft gloss for later review."}}],
    }


class ExtractionValidationTests(unittest.TestCase):
    def test_valid_candidate_and_separate_model_suggestion(self):
        data = extraction()
        self.assertEqual(validate(data, inventory()), [])

    def test_unknown_source_and_wrong_printed_page_are_rejected(self):
        data = extraction()
        citation = data["candidates"][0]["citations"][0]
        citation["source_id"] = "missing"
        citation["printed_page"] = 999
        errors = validate(data, inventory())
        self.assertTrue(any("unknown source_id" in error for error in errors))

        data = extraction()
        data["candidates"][0]["citations"][0]["printed_page"] = 999
        self.assertTrue(any("printed page does not match" in error for error in validate(data, inventory())))

    def test_explicit_tested_requires_observed_exercise_evidence(self):
        data = extraction()
        data["candidates"][0]["exercise_evidence"] = "explicitly_tested"
        errors = validate(data, inventory())
        self.assertTrue(any("requires observed exercise" in error for error in errors))
        data["candidates"][0]["citations"][0]["evidence_kind"] = "exercise_prompt"
        self.assertEqual(validate(data, inventory()), [])

    def test_suggestions_cannot_be_mislabeled_as_source_citations(self):
        data = extraction()
        data["suggestions"][0]["citations"] = [{"source_id": "src-a"}]
        self.assertTrue(any("Additional properties" in error for error in validate(data, inventory())))

    def test_duplicate_unit_ids_are_rejected(self):
        data = extraction()
        data["candidates"].append(copy.deepcopy(data["candidates"][0]))
        self.assertTrue(any("duplicates" in error for error in validate(data, inventory())))

    def test_schema_is_valid_draft_2020_12(self):
        from jsonschema import Draft202012Validator

        schema = json.loads((ROOT / "schemas" / "lesson-extraction.schema.json").read_text(encoding="utf-8"))
        Draft202012Validator.check_schema(schema)

    def test_editorial_asterisk_is_structured_only_when_visible_in_citation(self):
        data = extraction()
        data["candidates"][0]["editorial_markers"] = [{"marker": "*", "interpretation": "colloquial", "provenance": "learner_provided_publisher_convention"}]
        self.assertTrue(any("asterisk marker is not present" in error for error in validate(data, inventory())))
        data["candidates"][0]["citations"][0]["observed_text"] = "C'est génial*."
        self.assertEqual(validate(data, inventory()), [])


if __name__ == "__main__":
    unittest.main()
