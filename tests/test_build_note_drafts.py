import copy
import tempfile
import unittest
from pathlib import Path

from scripts.build_note_drafts import assemble, write_versioned


def fixtures(root: Path):
    approval_path = root / "approved.json"
    config_path = root / "note-types.json"
    config = {
        "schema_version": 1,
        "note_types": [
            {"name": "Cloze Bilingual", "direction": "active_recall", "field_names": ["Spanish Sentence", "Clozed Sentence", "Pronunciation", "Image", "Notes", "Audio"], "required_nonempty_fields": ["Spanish Sentence", "Clozed Sentence"], "cloze_field": "Clozed Sentence"},
            {"name": "Clozed Bilingual Reversed", "direction": "passive_recognition", "field_names": ["Original Sentence", "Clozed Sentence - Spanish", "Pronunciation", "Image", "Notes", "Audio"], "required_nonempty_fields": ["Original Sentence", "Clozed Sentence - Spanish"], "cloze_field": "Clozed Sentence - Spanish"},
        ],
    }
    approval = {"schema_version": 1, "lesson_id": "fr-new", "assessment_file": "assessment.json", "approval_status": "user_approved", "approved_by": "learner", "approved_at": "2026-12-20", "targets": [{"target": "se rendre compte de", "direction": "active_recall"}, {"target": "perdre la tête", "direction": "passive_recognition"}]}
    assessment = {"schema_version": 3, "lesson_id": "fr-new", "recommendations_approved": False, "entries": [{"expression": "se rendre compte de", "recommendation": "active", "acquisition_direction": "active_recall"}, {"expression": "perdre la tête", "recommendation": "passive", "acquisition_direction": "passive_recognition"}]}
    return approval_path, config_path, approval, config, assessment


def authored():
    return {"schema_version": 1, "lesson_id": "fr-new", "cards": [
        {"target": "perdre la tête", "direction": "passive_recognition", "intended_answer": "volvió loco", "fields": {"Original Sentence": "Il a perdu la tête.", "Clozed Sentence - Spanish": "Se {{c1::volvió loco}}.", "Pronunciation": "", "Image": "", "Notes": "", "Audio": ""}},
        {"target": "se rendre compte de", "direction": "active_recall", "intended_answer": "me suis rendu compte", "fields": {"Spanish Sentence": "Me di cuenta de que había olvidado las llaves.", "Clozed Sentence": "Je {{c1::me suis rendu compte}} que j’avais oublié mes clés.", "Pronunciation": "", "Image": "", "Notes": "", "Audio": ""}},
    ]}


class BuildNoteDraftTests(unittest.TestCase):
    def test_assembles_only_approved_pairs_in_manifest_order_and_exact_field_order(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            approval_path, config_path, approval, config, assessment = fixtures(root)
            draft = assemble(authored(), approval, config, approval_path, config_path, root / "drafts", assessment)
            self.assertEqual([(note["target"], note["direction"]) for note in draft["notes"]], [(row["target"], row["direction"]) for row in approval["targets"]])
            self.assertEqual(list(draft["notes"][0]["fields"]), config["note_types"][0]["field_names"])
            self.assertEqual(draft["draft_status"], "awaiting_user_review")

    def test_rejects_unapproved_or_missing_target_direction_pair(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            approval_path, config_path, approval, config, assessment = fixtures(root)
            data = authored()
            data["cards"].pop()
            with self.assertRaisesRegex(ValueError, "exactly match approved"):
                assemble(data, approval, config, approval_path, config_path, root / "drafts", assessment)
            data = authored()
            data["cards"][0]["target"] = "not approved"
            with self.assertRaisesRegex(ValueError, "exactly match approved"):
                assemble(data, approval, config, approval_path, config_path, root / "drafts", assessment)

    def test_rejects_content_that_does_not_cloze_its_one_declared_answer(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            approval_path, config_path, approval, config, assessment = fixtures(root)
            data = authored()
            data["cards"][1]["intended_answer"] = "ils sont partis"
            with self.assertRaisesRegex(ValueError, "intended_answer"):
                assemble(data, approval, config, approval_path, config_path, root / "drafts", assessment)

    def test_versioned_writer_preserves_existing_drafts(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            first = write_versioned(root, {"revision": 1})
            second = write_versioned(root, {"revision": 2})
            self.assertEqual([first.name, second.name], ["anki-note-drafts.v1.json", "anki-note-drafts.v2.json"])
            self.assertIn('"revision": 1', first.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
