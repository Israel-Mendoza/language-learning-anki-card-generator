"""No-provider integration gate over synthetic, non-proprietary lesson inputs."""
import copy
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.build_note_drafts import assemble, write_versioned
from scripts.diagnostic import prepare_batch, record_diagnostic_answer
from scripts.inventory_sources import apply_visual_inspection, build_inventory
from scripts.llap import cmd_finalize_review, cmd_record_review, validate_artifact
from scripts.validate_assessment import errors as assessment_errors
from scripts.validate_extraction import validate as extraction_errors
from scripts.workflow_state import (load_manifest, new_manifest, next_action, record_stage,
                                    register_source, save_manifest)
from tests.test_validate_assessment import base as base_assessment


ROOT = Path(__file__).resolve().parents[1]


def fake_png(path: Path):
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + b"\x00\x00\x00\x0dIHDR" + (900).to_bytes(4, "big") + (1200).to_bytes(4, "big") + b"test")


class MvpPipelineE2ETests(unittest.TestCase):
    def test_synthetic_lesson_resumes_and_reaches_approved_active_and_passive_drafts(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            manifest_path = root / "manifest.json"
            manifest = new_manifest("synthetic-fr-lesson", "Synthetic lesson", "French", "Fixture method")
            source_path = root / "page-1.png"
            fake_png(source_path)
            save_manifest(manifest_path, manifest)

            inventory = build_inventory([source_path])
            inventory = apply_visual_inspection(inventory, [{"source_id": inventory["sources"][0]["source_id"], "printed_page": 12, "printed_page_status": "visible", "readability": "readable"}])
            inventory_path = root / "inventory.json"
            inventory_path.write_text(json.dumps(inventory), encoding="utf-8")
            manifest = load_manifest(manifest_path)
            manifest["sources"] = [register_source(manifest, source_path, inventory["sources"][0]["source_id"])]
            record_stage(manifest, "inventory", inventory_path, {inventory["sources"][0]["source_id"]: inventory["sources"][0]["sha256"]})
            save_manifest(manifest_path, manifest)

            extraction = {"extraction_version": 1, "lesson_id": "synthetic-fr-lesson", "language": "French", "inventory_file": "inventory.json",
                          "candidates": [
                              {"unit_id": "u-active", "form": "se rendre compte de", "unit_type": "verb_complement_frame", "construction": "se rendre compte de + nom / que + indicatif", "source_presence": "verified", "exercise_evidence": "lesson_context", "citations": [{"source_id": inventory["sources"][0]["source_id"], "printed_page": 12, "location": "section A, example 1", "evidence_kind": "lesson_example", "observed_text": "Je me rends compte de mon erreur."}]},
                              {"unit_id": "u-passive", "form": "perdre la tête", "unit_type": "fixed_expression", "construction": None, "source_presence": "verified", "exercise_evidence": "lesson_context", "citations": [{"source_id": inventory["sources"][0]["source_id"], "printed_page": 12, "location": "section B, example 2", "evidence_kind": "lesson_example", "observed_text": "Il a perdu la tête."}]},
                          ], "suggestions": []}
            self.assertEqual(extraction_errors(extraction, inventory), [])
            extraction_path = root / "extraction.json"
            extraction_path.write_text(json.dumps(extraction), encoding="utf-8")
            manifest = load_manifest(manifest_path)
            record_stage(manifest, "extraction", extraction_path, {"inventory": inventory_path.read_text(encoding="utf-8")[:16]})
            batch = prepare_batch(extraction, manifest, 8)
            self.assertEqual(batch["total_unanswered"], 2)
            record_diagnostic_answer(manifest, "u-active", "passive", comment="I recognize it, but hesitate in production.")
            save_manifest(manifest_path, manifest)

            # Simulate interruption/restart: the already answered unit is not asked again.
            manifest = load_manifest(manifest_path)
            resumed = prepare_batch(extraction, manifest, 8)
            self.assertEqual([row["unit_id"] for row in resumed["batch"]], ["u-passive"])
            record_diagnostic_answer(manifest, "u-passive", "active", cognate_assisted=False)
            diagnostic_path = root / "diagnostic.json"
            diagnostic_path.write_text(json.dumps(manifest["learner_answers"]), encoding="utf-8")
            record_stage(manifest, "diagnostic", diagnostic_path, {"extraction": "unchanged"})
            save_manifest(manifest_path, manifest)

            assessment = base_assessment()
            assessment.update(schema_version=3, lesson_id="synthetic-fr-lesson", title="Synthetic lesson", language="French", source_notes=["Synthetic fixture only."], recommendations_approved=False)
            first = assessment["entries"][0]
            first.update(expression="se rendre compte de", learning_unit_type="verb_complement_frame", grammatical_frame="se rendre compte de + nom / que + indicatif", familiarity="passive", source_status="verified", source_presence="verified", exercise_evidence={"status": "lesson_context", "citations": [{"source_id": inventory["sources"][0]["source_id"], "location": "section A, example 1", "evidence": "Je me rends compte de mon erreur."}]}, production_gap="reported", acquisition_direction="active_recall", recommendation="active", recommendation_rationale="Useful construction with a reported production gap.", recommendation_basis=["familiarity", "production_gap", "learner_utility"], review_reasons=[], provisional=True)
            second = copy.deepcopy(first)
            second.update(expression="perdre la tête", learning_unit_type="fixed_expression", grammatical_frame=None, familiarity="active", exercise_evidence={"status": "lesson_context", "citations": [{"source_id": inventory["sources"][0]["source_id"], "location": "section B, example 2", "evidence": "Il a perdu la tête."}]}, production_gap="not_reported", acquisition_direction="passive_recognition", recommendation="passive", recommendation_rationale="Recognition practice is sufficient for this familiar expression.", recommendation_basis=["familiarity", "learner_utility"], review_reasons=[])
            assessment["entries"] = [first, second]
            assessment["counts"] = {"active": 1, "passive": 1, "exclude": 0, "review": 0}
            self.assertEqual(assessment_errors(assessment), [])
            assessment_path = root / "assessment.json"
            assessment_path.write_text(json.dumps(assessment), encoding="utf-8")
            manifest = load_manifest(manifest_path)
            record_stage(manifest, "assessment", assessment_path, {"diagnostic": "saved"})
            save_manifest(manifest_path, manifest)

            approvals = {"schema_version": 1, "lesson_id": "synthetic-fr-lesson", "assessment_file": str(assessment_path), "approval_status": "user_approved", "approved_by": "fixture learner", "approved_at": "2026-12-20", "targets": [{"target": "se rendre compte de", "direction": "active_recall"}, {"target": "perdre la tête", "direction": "passive_recognition"}]}
            approval_path = root / "approved.json"
            approval_path.write_text(json.dumps(approvals), encoding="utf-8")
            note_config = json.loads((ROOT / "schemas/note-types.json").read_text(encoding="utf-8"))
            config_path = root / "note-types.json"
            config_path.write_text(json.dumps(note_config), encoding="utf-8")
            authored = {"schema_version": 1, "lesson_id": "synthetic-fr-lesson", "cards": [
                {"target": "se rendre compte de", "direction": "active_recall", "intended_answer": "me suis rendu compte", "fields": {"Spanish Sentence": "Me di cuenta de que había cerrado la puerta.", "Clozed Sentence": "Je {{c1::me suis rendu compte}} que la porte était fermée."}},
                {"target": "perdre la tête", "direction": "passive_recognition", "intended_answer": "perdió la cabeza", "fields": {"Original Sentence": "Il a perdu la tête.", "Clozed Sentence - Spanish": "{{c1::Perdió la cabeza}} después de eso."}},
            ]}
            draft = assemble(authored, approvals, note_config, approval_path, config_path, root / "drafts", assessment)
            draft_path = write_versioned(root / "drafts", draft)
            self.assertEqual(validate_artifact("drafts", draft_path), [])
            manifest = load_manifest(manifest_path)
            record_stage(manifest, "targets", approval_path, {"assessment": "approved"})
            record_stage(manifest, "drafts", draft_path, {"targets": "approved"})
            save_manifest(manifest_path, manifest)

            for note in draft["notes"]:
                cmd_record_review(argparse_namespace(manifest_path, draft_path, note["target"], note["direction"]))
            approved_dir = root / "approved"
            cmd_finalize_review(argparse_namespace(manifest_path, draft_path, output_dir=approved_dir))
            approved_path = next(approved_dir.glob("*.json"))
            self.assertEqual(validate_artifact("drafts", approved_path), [])
            approved = json.loads(approved_path.read_text(encoding="utf-8"))
            self.assertEqual(approved["draft_status"], "approved")
            self.assertEqual({note["direction"] for note in approved["notes"]}, {"active_recall", "passive_recognition"})
            manifest = load_manifest(manifest_path)
            result_path = root / "validation.json"
            result_path.write_text(json.dumps({"result": "valid", "notes": len(approved["notes"])}), encoding="utf-8")
            record_stage(manifest, "validation", result_path, {"drafts": "valid"})
            record_stage(manifest, "approval", approved_path, {"validation": "valid"})
            save_manifest(manifest_path, manifest)
            self.assertEqual(next_action(load_manifest(manifest_path)), "complete")


def argparse_namespace(manifest_path, draft_path, target=None, direction=None, output_dir=None):
    import argparse
    if output_dir is None:
        return argparse.Namespace(manifest=str(manifest_path), draft=str(draft_path), target=target, direction=direction, decision="approve", reviewer="fixture learner", comment="synthetic review")
    return argparse.Namespace(manifest=str(manifest_path), draft=str(draft_path), approved_by="fixture learner", statement="Synthetic fixture passed.", output_dir=str(output_dir))


if __name__ == "__main__":
    unittest.main()
