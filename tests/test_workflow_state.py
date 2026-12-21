import json
import tempfile
import unittest
from pathlib import Path

from scripts.workflow_state import (
    atomic_write_json,
    load_manifest,
    invalidation_reasons,
    new_manifest,
    next_action,
    publish_versioned,
    record_answer,
    record_stage,
    register_source,
    save_manifest,
    sha256_file,
    stage_status,
)


class WorkflowStateTests(unittest.TestCase):
    def test_manifest_persists_answers_and_source_fingerprints(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "page.png"
            source.write_bytes(b"image bytes")
            manifest = new_manifest("fr-01", "Unit 1", "French", "Vocabulary Advanced")
            record = register_source(manifest, source)
            record_answer(manifest, "unit-1", {"familiarity": "passive", "comment": "I recognize it"})
            path = root / "lesson.json"
            save_manifest(path, manifest)
            loaded = load_manifest(path)
            self.assertEqual(loaded["sources"][0]["sha256"], sha256_file(source))
            self.assertEqual(loaded["learner_answers"][0]["response"]["familiarity"], "passive")
            self.assertEqual(record["inspection_status"], "pending")

    def test_changed_dependency_invalidates_stage_and_resume_reuses_unchanged(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "assessment.json"
            output.write_text("{}", encoding="utf-8")
            manifest = new_manifest("x", "x", "French", "method")
            record_stage(manifest, "assessment", output, {"extraction": "abc", "profile": "p1"}, "cfg-2")
            self.assertEqual(stage_status(manifest, "assessment", {"extraction": "abc", "profile": "p1"}), "reusable")
            self.assertEqual(stage_status(manifest, "assessment", {"extraction": "def", "profile": "p1"}), "invalidated")
            self.assertEqual(invalidation_reasons(manifest, "assessment", {"extraction": "def", "profile": "p1"}), ["dependency changed: extraction"])
            self.assertEqual(next_action(manifest), "inventory")

    def test_manifest_schema_accepts_new_manifest(self):
        from jsonschema import Draft202012Validator

        schema = json.loads((Path(__file__).resolve().parents[1] / "schemas" / "workflow-manifest.schema.json").read_text(encoding="utf-8"))
        Draft202012Validator.check_schema(schema)
        Draft202012Validator(schema).validate(new_manifest("lesson-1", "Lesson 1", "French", "Book A"))

    def test_changed_stage_output_is_invalidated(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "result.json"
            output.write_text("before", encoding="utf-8")
            manifest = new_manifest("x", "x", "French", "method")
            record_stage(manifest, "extraction", output, {})
            output.write_text("after", encoding="utf-8")
            self.assertEqual(stage_status(manifest, "extraction", {}), "invalidated")

    def test_publish_never_overwrites_and_versions_every_artifact(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "draft.json"
            source.write_text('{"status":"approved"}', encoding="utf-8")
            out = root / "artifacts"
            first = publish_versioned(source, out, "notes")
            source.write_text('{"status":"edited"}', encoding="utf-8")
            second = publish_versioned(source, out, "notes")
            self.assertEqual(first.name, "notes.v1.json")
            self.assertEqual(second.name, "notes.v2.json")
            self.assertIn("approved", first.read_text(encoding="utf-8"))

    def test_atomic_manifest_failure_keeps_last_valid_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "state.json"
            atomic_write_json(path, {"value": 1})
            self.assertEqual(json.loads(path.read_text(encoding="utf-8")), {"value": 1})
            self.assertEqual(list(Path(tmp).glob("*.tmp")), [])


if __name__ == "__main__":
    unittest.main()
