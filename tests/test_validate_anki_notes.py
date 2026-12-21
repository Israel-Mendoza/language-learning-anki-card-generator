"""Deterministic tests for the approved note-draft validator.

Scope: structure, lifecycle flags, approval records, field names/order, cloze
mechanics, and the specific editorial decisions approved by the user for
Lesson 15 (e.g., the à contrecœur cue must not use "contra su voluntad").
These tests deliberately do NOT attempt to validate linguistic naturalness,
semantic alignment, or register appropriateness: that remains a human/model
review responsibility.
"""
import contextlib, importlib.util, io, json, re, sys, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("note_validator", ROOT / "scripts/validate_anki_notes.py")
v = importlib.util.module_from_spec(spec); spec.loader.exec_module(v)


def sample():
    return json.loads((ROOT / "output/lesson-15-cloze-bilingual-drafts.json").read_text(encoding="utf8"))


def sample16():
    return json.loads((ROOT / "output/lesson-16-cloze-bilingual-drafts.json").read_text(encoding="utf8"))


def note(data, target):
    return next(n for n in data["notes"] if n["target"] == target)


class NoteValidationTests(unittest.TestCase):
    def test_valid_six_drafts(self):
        self.assertEqual(v.errors(sample()), [])

    def test_requires_user_approval(self):
        d = sample(); d["active_acquisition_approval"] = "inferred"
        self.assertTrue(any("active_acquisition_approval" in x for x in v.errors(d)))

    def test_drafts_await_review(self):
        d = sample(); d["draft_status"] = "accepted"
        self.assertTrue(any("draft_status" in x for x in v.errors(d)))

    # ---- approved status and approval-record requirements ----

    def test_approved_requires_approval_record(self):
        d = sample(); d.pop("approval_record")
        self.assertTrue(any("approval_record" in x for x in v.errors(d)))

    def test_approval_record_must_record_passed_human_review(self):
        d = sample(); d["approval_record"]["result"] = "pending"
        self.assertTrue(any("approval_record.result" in x for x in v.errors(d)))

    def test_approval_record_count_must_match_notes(self):
        d = sample(); d["approval_record"]["notes_reviewed"] = 5
        self.assertTrue(any("notes_reviewed" in x for x in v.errors(d)))

    def test_approval_record_not_allowed_while_awaiting_review(self):
        d = sample(); d["draft_status"] = "awaiting_user_review"
        self.assertTrue(any("only valid when draft_status is approved" in x for x in v.errors(d)))

    def test_awaiting_review_without_record_is_valid(self):
        d = sample(); d["draft_status"] = "awaiting_user_review"; d.pop("approval_record")
        self.assertEqual(v.errors(d), [])

    def test_exact_fields_and_order(self):
        d = sample(); d["notes"][0]["fields"]["Front"] = "x"
        self.assertTrue(any("exact field names" in x for x in v.errors(d)))

    def test_one_cloze_only(self):
        d = sample(); d["notes"][0]["fields"]["Clozed Sentence"] = "{{c1::x}} {{c1::y}}"
        self.assertTrue(any("exactly one" in x for x in v.errors(d)))

    def test_target_membership_and_order(self):
        d = sample(); d["notes"][0]["target"] = "unapproved"
        self.assertTrue(any("approved target" in x for x in v.errors(d)))

    def test_exact_note_count(self):
        d = sample(); d["notes"].pop()
        self.assertTrue(any("exactly six" in x for x in v.errors(d)))

    # ---- approved editorial-decision regression checks ----

    def test_contrecoeur_cue_avoids_coercion_phrasing(self):
        n = note(sample(), "à contrecœur")
        self.assertNotIn("contra su voluntad", n["fields"]["Spanish Sentence"])
        self.assertIn("regañadientes", n["fields"]["Spanish Sentence"])

    def test_coup_de_tete_french_has_no_redundant_tail(self):
        n = note(sample(), "sur un coup de tête")
        s = n["fields"]["Clozed Sentence"]
        self.assertTrue(s.endswith("}}."), s)
        self.assertNotIn("sans vraiment", s)

    def test_se_presenter_uses_admissions_context(self):
        n = note(sample(), "se présenter à")
        self.assertIn("concurso", n["fields"]["Spanish Sentence"])
        self.assertNotIn("examen", n["fields"]["Spanish Sentence"])
        self.assertIn("concours d'entrée", n["fields"]["Clozed Sentence"])

    def test_tirage_noun_explained_in_notes(self):
        n = note(sample(), "tirer au sort / tirage au sort")
        self.assertIn("tirage au sort", n["fields"]["Notes"])

    def test_spanish_cue_and_french_sentence_are_distinct(self):
        d = sample()
        for n in d["notes"]:
            self.assertNotEqual(
                n["fields"]["Spanish Sentence"].strip(),
                n["fields"]["Clozed Sentence"].strip(),
                n["target"],
            )


class Lesson16NoteValidationTests(unittest.TestCase):
    """Lesson 16: five approved active-production targets, one lexical target per card."""

    def test_valid_five_drafts(self):
        self.assertEqual(v.errors(sample16()), [])

    def test_lesson16_requires_user_approval(self):
        d = sample16(); d["active_acquisition_approval"] = "inferred"
        self.assertTrue(any("active_acquisition_approval" in x for x in v.errors(d)))

    def test_lesson16_approved_status_requires_approval_record(self):
        d = sample16(); d.pop("approval_record")
        self.assertTrue(any("approval_record" in x for x in v.errors(d)))

    def test_lesson16_exact_fields_and_order(self):
        d = sample16(); d["notes"][0]["fields"]["Front"] = "x"
        self.assertTrue(any("exact field names" in x for x in v.errors(d)))

    def test_lesson16_one_cloze_only(self):
        d = sample16(); d["notes"][0]["fields"]["Clozed Sentence"] = "{{c1::x}} {{c1::y}}"
        self.assertTrue(any("exactly one" in x for x in v.errors(d)))

    def test_lesson16_target_membership_and_order(self):
        d = sample16(); d["notes"][0]["target"] = "unapproved"
        self.assertTrue(any("approved target" in x for x in v.errors(d)))

    def test_lesson16_exact_note_count(self):
        d = sample16(); d["notes"].pop()
        self.assertTrue(any("exactly five" in x for x in v.errors(d)))

    def test_lesson16_assessment_file_must_match_lesson(self):
        d = sample16(); d["assessment_file"] = "output/lesson-15-assessment-v2.json"
        self.assertTrue(any("assessment_file" in x for x in v.errors(d)))

    def test_lesson16_single_lexical_target_per_card(self):
        d = sample16()
        for n in d["notes"]:
            s = n["fields"]["Clozed Sentence"]
            self.assertEqual(s.count("{{c1::"), 1, n["target"])
            m = re.search(r"\{\{c1::(.+?)\}\}", s)
            self.assertIsNotNone(m, n["target"])
            target = m.group(1).strip()
            for forbidden in ("/", "=", " ou "):
                self.assertNotIn(forbidden, target, f"{n['target']} cloze contains {forbidden!r}")

    def test_lesson16_no_alternative_targets_smuggled(self):
        d = sample16()
        alternatives = {
            "prendre contact avec": ["entrer en contact", "se mettre en contact"],
            "convaincre quelqu'un de + infinitif": ["persuad", "dissuad"],
            "inciter quelqu'un à + infinitif": ["pouss"],
            "tenir parole": ["tenir sa promesse"],
            "conseiller": ["recommander", "déconseiller"],
        }
        for n in d["notes"]:
            cloze = n["fields"]["Clozed Sentence"]
            for alt in alternatives.get(n["target"], []):
                self.assertNotIn(alt, cloze, f"{n['target']} cloze contains alternative {alt!r}")


class GenericNoteValidationTests(unittest.TestCase):
    def setUp(self):
        self.approvals = {
            "schema_version": 1,
            "lesson_id": "lesson-13",
            "assessment_file": "assessment-v3.json",
            "approval_status": "user_approved",
            "approved_by": "learner",
            "approved_at": "2026-12-20",
            "targets": [
                {"target": "se rendre compte de", "direction": "active_recall"},
                {"target": "perdre la tête", "direction": "passive_recognition"},
            ],
        }
        self.note_types = json.loads((ROOT / "schemas/note-types.json").read_text(encoding="utf8"))
        self.assessment = {
            "schema_version": 3,
            "lesson_id": "lesson-13",
            "entries": [
                {"expression": "se rendre compte de", "recommendation": "active", "acquisition_direction": "active_recall"},
                {"expression": "perdre la tête", "recommendation": "passive", "acquisition_direction": "passive_recognition"},
            ],
        }
        self.drafts = {
            "schema_version": 2,
            "lesson_id": "lesson-13",
            "approved_targets_file": "lesson-13-approvals.json",
            "note_type_config_file": "../schemas/note-types.json",
            "draft_status": "awaiting_user_review",
            "notes": [
                {"target": "se rendre compte de", "direction": "active_recall", "note_type": "Cloze Bilingual", "fields": {
                    "Spanish Sentence": "Me di cuenta de que había olvidado las llaves.",
                    "Clozed Sentence": "Je {{c1::me suis rendu compte}} que j'avais oublié mes clés.",
                    "Pronunciation": "", "Image": "", "Notes": "", "Audio": "",
                }},
                {"target": "perdre la tête", "direction": "passive_recognition", "note_type": "Clozed Bilingual Reversed", "fields": {
                    "Original Sentence": "Il a perdu la tête après cette journée interminable.",
                    "Clozed Sentence - Spanish": "Se {{c1::volvió loco}} después de ese día interminable.",
                    "Pronunciation": "", "Image": "", "Notes": "", "Audio": "",
                }},
            ],
        }

    def test_valid_generic_active_and_passive_drafts(self):
        self.assertEqual(v.errors(self.drafts, self.approvals, self.note_types, self.assessment), [])

    def test_approved_membership_is_checked_against_manifest(self):
        d = json.loads(json.dumps(self.drafts))
        d["notes"][0]["target"] = "unapproved target"
        self.assertTrue(any("manifest order" in x or "not present in the referenced assessment" in x for x in v.errors(d, self.approvals, self.note_types, self.assessment)))

    def test_manifest_direction_must_match_referenced_assessment(self):
        approvals = json.loads(json.dumps(self.approvals))
        approvals["targets"][0]["direction"] = "passive_recognition"
        self.assertTrue(any("does not match its assessment recommendation" in x for x in v.errors(self.drafts, approvals, self.note_types, self.assessment)))

    def test_direction_must_match_approval_and_note_type(self):
        d = json.loads(json.dumps(self.drafts))
        d["notes"][0]["direction"] = "passive_recognition"
        self.assertTrue(any("manifest order" in x or "does not match configured" in x for x in v.errors(d, self.approvals, self.note_types, self.assessment)))

    def test_fields_must_match_configured_names_and_order(self):
        d = json.loads(json.dumps(self.drafts))
        d["notes"][0]["fields"] = dict(reversed(list(d["notes"][0]["fields"].items())))
        self.assertTrue(any("configured names and order" in x for x in v.errors(d, self.approvals, self.note_types, self.assessment)))

    def test_rejects_multiple_or_non_c1_clozes(self):
        for value in ("{{c1::x}} {{c1::y}}", "{{c2::x}}", "{{c1::}}"):
            d = json.loads(json.dumps(self.drafts))
            d["notes"][0]["fields"]["Clozed Sentence"] = value
            self.assertTrue(v.errors(d, self.approvals, self.note_types, self.assessment), value)

    def test_cloze_must_be_in_configured_field_only(self):
        d = json.loads(json.dumps(self.drafts))
        d["notes"][0]["fields"]["Notes"] = "{{c1::extra}}"
        self.assertTrue(any("only in configured field" in x for x in v.errors(d, self.approvals, self.note_types, self.assessment)))

    def test_rejects_multiple_answer_markers_in_cloze(self):
        d = json.loads(json.dumps(self.drafts))
        d["notes"][0]["fields"]["Clozed Sentence"] = "Je {{c1::me suis rendu compte / ai réalisé}} de la situation."
        self.assertTrue(any("multiple answer options" in x for x in v.errors(d, self.approvals, self.note_types, self.assessment)))

    def test_approved_drafts_need_matching_review_record(self):
        d = json.loads(json.dumps(self.drafts))
        d["draft_status"] = "approved"
        d["approval_record"] = {"review_type": "human_linguistic_review", "result": "passed", "notes_reviewed": 1, "approved_by": "learner", "date": "2026-12-20", "statement": "Reviewed"}
        self.assertTrue(any("notes_reviewed" in x for x in v.errors(d, self.approvals, self.note_types, self.assessment)))

    def test_manifest_must_be_user_approved_and_match_lesson(self):
        approvals = json.loads(json.dumps(self.approvals))
        approvals["approval_status"] = "pending"
        self.assertTrue(any("approval_status" in x for x in v.errors(self.drafts, approvals, self.note_types, self.assessment)))
        approvals["approval_status"] = "user_approved"
        approvals["lesson_id"] = "lesson-14"
        self.assertTrue(any("lesson_id does not match" in x for x in v.errors(self.drafts, approvals, self.note_types, self.assessment)))

    def test_malformed_direction_returns_validation_error(self):
        d = json.loads(json.dumps(self.drafts))
        d["notes"][0]["direction"] = {"unexpected": "object"}
        self.assertTrue(any("direction invalid" in x for x in v.errors(d, self.approvals, self.note_types, self.assessment)))

    def test_cli_loads_manifest_and_note_config_from_draft_references(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "schemas").mkdir()
            (root / "output").mkdir()
            (root / "schemas/note-types.json").write_text(json.dumps(self.note_types), encoding="utf8")
            (root / "output/lesson-13-approvals.json").write_text(json.dumps(self.approvals), encoding="utf8")
            (root / "output/assessment-v3.json").write_text(json.dumps(self.assessment), encoding="utf8")
            (root / "output/drafts.json").write_text(json.dumps(self.drafts), encoding="utf8")
            argv = ["validate_anki_notes.py", str(root / "output/drafts.json")]
            stdout = io.StringIO()
            with patch.object(sys, "argv", argv), contextlib.redirect_stdout(stdout):
                result = v.main()
            self.assertEqual(result, 0)
            self.assertIn("schema v2", stdout.getvalue())

    def test_note_errors_include_standard_json_schema_failures(self):
        d = json.loads(json.dumps(self.drafts))
        d["unexpected"] = True
        self.assertTrue(any("anki-notes-v2.schema.json" in x for x in v.errors(d, self.approvals, self.note_types, self.assessment)))

    def test_all_note_schemas_are_valid_draft_2020_12(self):
        from jsonschema.validators import validator_for
        for name in ("anki-notes.schema.json", "anki-notes-v2.schema.json", "approved-targets.schema.json", "note-type-config.schema.json"):
            schema = json.loads((ROOT / "schemas" / name).read_text(encoding="utf8"))
            validator_for(schema).check_schema(schema)

    def test_generic_schema_documents_dynamic_fields_and_directions(self):
        schema = json.loads((ROOT / "schemas/anki-notes-v2.schema.json").read_text(encoding="utf8"))
        self.assertEqual(schema["properties"]["schema_version"]["const"], 2)
        self.assertEqual(schema["properties"]["notes"]["items"]["properties"]["direction"]["enum"], ["active_recall", "passive_recognition"])
        self.assertIn("fields", schema["properties"]["notes"]["items"]["required"])
        for name in ("approved-targets.schema.json", "note-type-config.schema.json"):
            json.loads((ROOT / "schemas" / name).read_text(encoding="utf8"))



if __name__ == "__main__":
    unittest.main()
