import copy
import json
import tempfile
import unittest
from pathlib import Path

from scripts.apply_cle_register_convention import update_assessment, write_new_version
from tests.test_validate_assessment import base


class CleRegisterCorrectionTests(unittest.TestCase):
    def test_mixed_alternatives_keep_per_form_markedness(self):
        data = base()
        data["schema_version"] = 3
        data["source_notes"] = ["Asterisk footnote markers appear; register labels are model estimates.", "Frequency and register values other than 'unknown' are model estimates."]
        data["entries"][0]["expression"] = "un échec / un four*"
        data["entries"][0]["register"] = {"value": "unknown", "rationale": "Asterisk unclear.", "basis": "model_estimate"}
        before = copy.deepcopy(data)
        updated = update_assessment(data)
        entry = updated["entries"][0]
        self.assertEqual(entry["register"]["value"], "unknown")
        self.assertEqual([(item["form"], item["value"]) for item in entry["register_annotations"]], [("un échec", "unknown"), ("un four*", "informal")])
        self.assertEqual(data, before)
        self.assertFalse(any("register labels are model estimates" in note for note in updated["source_notes"]))

    def test_all_marked_forms_get_informal_source_explicit_register(self):
        data = base()
        data["schema_version"] = 3
        data["entries"][0]["expression"] = "un navet*"
        updated = update_assessment(data)
        self.assertEqual(updated["entries"][0]["register"]["value"], "informal")
        self.assertEqual(updated["entries"][0]["register"]["basis"], "source_explicit")

    def test_writer_creates_separate_json_and_markdown_versions(self):
        with tempfile.TemporaryDirectory() as tmp:
            data = base()
            data["title"] = "Assessment"
            first_json, first_md = write_new_version(Path(tmp), data)
            second_json, second_md = write_new_version(Path(tmp), data)
            self.assertEqual([first_json.name, first_md.name], ["assessment-cle.v1.json", "assessment-cle.v1.md"])
            self.assertEqual([second_json.name, second_md.name], ["assessment-cle.v2.json", "assessment-cle.v2.md"])
            self.assertTrue(first_json.exists() and first_md.exists())


if __name__ == "__main__":
    unittest.main()
