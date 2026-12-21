import argparse
import json
import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import sys

from scripts.build_note_drafts import assemble, write_versioned
from scripts.llap import cmd_approve_targets, cmd_finalize_review, cmd_record_review, cmd_start, main, status_text, validate_artifact
from scripts.workflow_state import load_manifest, new_manifest, save_manifest


class LlapCliTests(unittest.TestCase):
    def test_cli_start_inventory_status_resume_and_validate(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            image = root / "page-1.png"
            image.write_bytes(b"\x89PNG\r\n\x1a\n" + b"\x00\x00\x00\x0dIHDR" + (12).to_bytes(4, "big") + (8).to_bytes(4, "big") + b"fixture")
            session = root / "session"
            calls = [
                ["llap.py", "start", str(session), "--lesson-id", "fr-1", "--title", "Lesson 1", "--language", "French", "--method", "Book A"],
                ["llap.py", "inventory", str(session / "manifest.json"), str(image), "--output-dir", str(session / "inventories")],
                ["llap.py", "status", str(session / "manifest.json")],
                ["llap.py", "resume", str(session / "manifest.json")],
                ["llap.py", "validate", str(session / "manifest.json"), "--stage", "inventory"],
            ]
            for argv in calls:
                with patch.object(sys, "argv", argv), patch("sys.stdout", new_callable=io.StringIO):
                    self.assertEqual(main(), 0)
            state = load_manifest(session / "manifest.json")
            self.assertEqual(state["validation_results"][-1]["result"], "valid")

    def test_start_status_and_resume_manifest_basics(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            args = argparse.Namespace(session_dir=str(root / "session"), lesson_id="fr-1", title="Lesson 1", language="French", method="Book A")
            with patch("builtins.print"):
                self.assertEqual(cmd_start(args), 0)
            manifest = root / "session" / "manifest.json"
            self.assertIn("Next action", status_text(manifest))
            with patch("builtins.print"):
                with self.assertRaises(FileExistsError):
                    cmd_start(args)

    def _draft(self, root: Path):
        approvals_path = root / "approved.json"
        config_path = root / "note-types.json"
        assessment_path = root / "assessment.json"
        config = {"schema_version": 1, "note_types": [{"name": "Cloze Bilingual", "direction": "active_recall", "field_names": ["Spanish Sentence", "Clozed Sentence", "Pronunciation", "Image", "Notes", "Audio"], "required_nonempty_fields": ["Spanish Sentence", "Clozed Sentence"], "cloze_field": "Clozed Sentence"}]}
        approval = {"schema_version": 1, "lesson_id": "fr-1", "assessment_file": str(assessment_path), "approval_status": "user_approved", "approved_by": "learner", "approved_at": "2026-12-20", "targets": [{"target": "se rendre compte de", "direction": "active_recall"}]}
        assessment = {"schema_version": 3, "lesson_id": "fr-1", "entries": [{"expression": "se rendre compte de", "recommendation": "active", "acquisition_direction": "active_recall"}]}
        authored = {"schema_version": 1, "lesson_id": "fr-1", "cards": [{"target": "se rendre compte de", "direction": "active_recall", "intended_answer": "me suis rendu compte", "fields": {"Spanish Sentence": "Me di cuenta de que salió tarde.", "Clozed Sentence": "Je {{c1::me suis rendu compte}} qu’il était tard."}}]}
        for path, data in ((approvals_path, approval), (config_path, config), (assessment_path, assessment)):
            path.write_text(json.dumps(data), encoding="utf-8")
        draft = assemble(authored, approval, config, approvals_path, config_path, root / "drafts", assessment)
        draft_path = write_versioned(root / "drafts", draft)
        return draft_path

    def test_per_card_review_and_batch_finalization_create_new_approved_version(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            draft_path = self._draft(root)
            manifest_path = root / "manifest.json"
            save_manifest(manifest_path, new_manifest("fr-1", "Lesson 1", "French", "Book A"))
            args = argparse.Namespace(manifest=str(manifest_path), draft=str(draft_path), target="se rendre compte de", direction="active_recall", decision="approve", reviewer="learner", comment="Looks good.")
            cmd_record_review(args)
            finalize = argparse.Namespace(manifest=str(manifest_path), draft=str(draft_path), approved_by="learner", statement="Reviewed each card for meaning, grammar, and ambiguity.", output_dir=str(root / "approved drafts"))
            with patch("builtins.print"):
                self.assertEqual(cmd_finalize_review(finalize), 0)
            outputs = list((root / "approved drafts").glob("*.json"))
            self.assertEqual(len(outputs), 1)
            approved = json.loads(outputs[0].read_text(encoding="utf-8"))
            self.assertEqual(approved["draft_status"], "approved")
            self.assertEqual(approved["approval_record"]["notes_reviewed"], 1)
            self.assertEqual(validate_artifact("drafts", outputs[0]), [])
            self.assertEqual(json.loads(draft_path.read_text(encoding="utf-8"))["draft_status"], "awaiting_user_review")
            state = load_manifest(manifest_path)
            self.assertEqual(state["approvals"][-1]["record_type"], "batch_review")

    def test_changed_draft_requires_reviews_to_be_repeated(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            draft_path = self._draft(root)
            manifest_path = root / "manifest.json"
            save_manifest(manifest_path, new_manifest("fr-1", "Lesson 1", "French", "Book A"))
            args = argparse.Namespace(manifest=str(manifest_path), draft=str(draft_path), target="se rendre compte de", direction="active_recall", decision="approve", reviewer="learner", comment="Looks good.")
            cmd_record_review(args)
            draft = json.loads(draft_path.read_text(encoding="utf-8"))
            draft["notes"][0]["fields"]["Notes"] = "Changed after review."
            draft_path.write_text(json.dumps(draft), encoding="utf-8")
            finalize = argparse.Namespace(manifest=str(manifest_path), draft=str(draft_path), approved_by="learner", statement="Passed.", output_dir=str(root / "approved"))
            with self.assertRaisesRegex(ValueError, "every card must have a latest approve"):
                cmd_finalize_review(finalize)

    def test_target_approval_is_saved_as_manifest_and_must_match_assessment_direction(self):
        from tests.test_validate_assessment import base

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            state_path = root / "manifest.json"
            save_manifest(state_path, new_manifest("x", "x", "French", "Book A"))
            assessment = base()
            assessment["schema_version"] = 3
            entry = assessment["entries"][0]
            entry.update(familiarity="unknown", acquisition_direction="active_recall", recommendation="active",
                         recommendation_rationale="Useful construction", recommendation_basis=["learner_utility"], provisional=True)
            assessment["counts"] = {"active": 1, "passive": 0, "exclude": 0, "review": 0}
            assessment["lesson_id"] = "x"
            assessment_path = root / "assessment.json"
            assessment_path.write_text(json.dumps(assessment), encoding="utf-8")
            decisions_path = root / "decisions.json"
            decisions_path.write_text(json.dumps([{"target": "décider de", "direction": "active_recall"}]), encoding="utf-8")
            args = argparse.Namespace(manifest=str(state_path), assessment=str(assessment_path), decisions=str(decisions_path), approved_by="learner", output_dir=str(root / "approvals"))
            with patch("builtins.print"):
                self.assertEqual(cmd_approve_targets(args), 0)
            approvals_path = next((root / "approvals").glob("*.json"))
            approvals = json.loads(approvals_path.read_text(encoding="utf-8"))
            self.assertEqual(approvals["approval_status"], "user_approved")
            self.assertEqual(load_manifest(state_path)["target_decisions"][0]["targets"][0]["target"], "décider de")
            decisions_path.write_text(json.dumps([{"target": "décider de", "direction": "passive_recognition"}]), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "not a recommended target/direction"):
                cmd_approve_targets(args)


if __name__ == "__main__":
    unittest.main()
