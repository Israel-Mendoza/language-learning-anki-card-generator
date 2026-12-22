import csv
import io
import json
import tempfile
import unittest
from pathlib import Path

from scripts.export_anki_text import render_tsv, write_versioned


class ExportAnkiTextTests(unittest.TestCase):
    def setUp(self):
        self.config = json.loads(Path("schemas/note-types.json").read_text(encoding="utf-8"))
        self.draft = {
            "schema_version": 2,
            "draft_status": "approved",
            "notes": [
                {"note_type": "Cloze Bilingual", "fields": {"Spanish Sentence": "¿Qué onda?", "Clozed Sentence": "{{c1::salut}}"}},
                {"note_type": "Clozed Bilingual Reversed", "fields": {"Original Sentence": "Ça va ?", "Clozed Sentence - Spanish": "{{c1::¿Qué tal?}}"}},
            ],
        }

    def test_mixed_export_has_note_type_column_and_keeps_field_order(self):
        content = render_tsv(self.draft, self.config)
        lines = content.splitlines()
        self.assertIn("#notetype column:1", lines)
        self.assertEqual(lines[3], "#columns:Note Type\tField 1\tField 2\tField 3\tField 4\tField 5\tField 6")
        rows = list(csv.reader(io.StringIO("\n".join(lines[4:]), newline=""), delimiter="\t"))
        self.assertEqual(rows[0][:3], ["Cloze Bilingual", "¿Qué onda?", "{{c1::salut}}"])
        self.assertEqual(rows[1][:3], ["Cloze Bilingual Reversed", "Ça va ?", "{{c1::¿Qué tal?}}"])

    def test_single_type_uses_configured_field_names(self):
        content = render_tsv(self.draft, self.config, "Cloze Bilingual")
        self.assertIn("#notetype:Cloze Bilingual", content)
        self.assertIn("#columns:Spanish Sentence\tClozed Sentence\tPronunciation\tImage\tNotes\tAudio", content)
        self.assertEqual(len(content.splitlines()), 5)

    def test_single_type_can_export_with_corrected_collection_note_type_name(self):
        content = render_tsv(
            self.draft,
            self.config,
            "Clozed Bilingual Reversed",
            "Cloze Bilingual Reversed",
        )
        self.assertIn("#notetype:Cloze Bilingual Reversed", content)
        self.assertNotIn("#notetype:Clozed Bilingual Reversed", content)
        self.assertIn("#columns:Original Sentence\tClozed Sentence - Spanish\tPronunciation\tImage\tNotes\tAudio", content)

    def test_legacy_alias_filter_exports_under_canonical_name(self):
        content = render_tsv(self.draft, self.config, "Clozed Bilingual Reversed")
        self.assertIn("#notetype:Cloze Bilingual Reversed", content)

    def test_note_type_name_override_requires_single_type_filter(self):
        with self.assertRaises(ValueError):
            render_tsv(self.draft, self.config, anki_note_type_name="Cloze Bilingual Reversed")

    def test_rejects_unapproved_draft(self):
        self.draft["draft_status"] = "draft"
        with self.assertRaises(ValueError):
            render_tsv(self.draft, self.config)

    def test_versioned_writer_does_not_overwrite(self):
        with tempfile.TemporaryDirectory() as directory:
            first = write_versioned(Path(directory), "one")
            second = write_versioned(Path(directory), "two")
            self.assertEqual(first.name, "anki-import.v1.tsv")
            self.assertEqual(second.name, "anki-import.v2.tsv")
            self.assertEqual(first.read_text(encoding="utf-8"), "one")
            self.assertEqual(second.read_text(encoding="utf-8"), "two")


if __name__ == "__main__":
    unittest.main()
