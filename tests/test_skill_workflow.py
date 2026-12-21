"""Contract checks for the composable language-learning skill bundle."""
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / ".agents" / "skills"
PIPELINE = SKILLS / "language-learning-anki" / "SKILL.md"
FRENCH = SKILLS / "french-language" / "SKILL.md"
METHOD = SKILLS / "vocabulaire-progressif-francais-avance" / "SKILL.md"
DIAGNOSTIC = SKILLS / "language-learning-anki" / "references" / "diagnostic-template.md"


def read(path):
    return path.read_text(encoding="utf8")


class SkillBundleTests(unittest.TestCase):
    def test_three_distinct_skills_exist_with_matching_names(self):
        for path, name in [
            (PIPELINE, "language-learning-anki"),
            (FRENCH, "french-language"),
            (METHOD, "vocabulaire-progressif-francais-avance"),
        ]:
            self.assertTrue(path.is_file(), path)
            frontmatter = read(path).split("---", 2)[1]
            self.assertRegex(frontmatter, rf"(?m)^name: {re.escape(name)}$")
            self.assertRegex(frontmatter, r"(?m)^description: .+")

    def test_pipeline_routes_to_language_and_method_skills(self):
        body = read(PIPELINE).lower()
        self.assertIn("one skill for the target language", body)
        self.assertIn("textbook/learning-method skill", body)
        self.assertIn("cannot override evidence, approval", body)

    def test_diagnostic_keeps_not_known_distinct_from_unknown(self):
        body = read(DIAGNOSTIC)
        for value in ("`active`", "`passive`", "`not_known`", "`unsure`", "`unknown`"):
            self.assertIn(value, body)
        self.assertIn("never merge them", body.lower())
        self.assertIn("one answer per unit", body.lower())

    def test_diagnostic_requires_item_level_source_locations(self):
        pipeline = read(PIPELINE).lower()
        template = read(DIAGNOSTIC).lower()
        self.assertIn("exact source location beside every item", pipeline)
        self.assertIn("every row", template)
        self.assertIn("do not rely on a general source summary", template)

    def test_pipeline_separates_familiarity_from_acquisition_direction(self):
        body = read(PIPELINE)
        self.assertIn("**Familiarity:**", body)
        self.assertIn("**Acquisition direction:**", body)
        self.assertIn("legacy schema v2 cannot represent `not_known`", body.lower())
        self.assertIn("schema v3 represents `active`, `passive`, `not_known`", body.lower())
        self.assertIn("schemas/assessment-v3.schema.json", body)

    def test_mexican_spanish_and_single_answer_constraints_are_in_pipeline(self):
        body = read(PIPELINE).lower()
        self.assertIn("natural mexican spanish", body)
        self.assertIn("do not euphemize", body)
        self.assertIn("one intended answer", body)
        self.assertIn("different examples and contexts", body)

    def test_french_and_method_skills_have_separate_responsibilities(self):
        french = read(FRENCH).lower()
        method = read(METHOD).lower()
        self.assertIn("government/preposition", french)
        self.assertIn("mexican spanish", french)
        self.assertIn("printed page numbers", method)
        self.assertIn("not a universal page template", method)
        self.assertIn("explicitly_tested", method)

    def test_cle_asterisk_is_a_known_colloquial_register_marker(self):
        method = read(METHOD).lower()
        convention = read(ROOT / ".agents/skills/language-learning-anki/references/cle-international-markers.md").lower()
        self.assertIn("trailing `*` marks that expression as colloquial", method)
        self.assertIn("publisher: cle international", method)
        self.assertIn("do not ask the learner to decode the marker again", convention)
        self.assertIn("does **not** by itself mean vulgar", convention)
        self.assertIn("do not apply the marker to the entire group", method)

    def test_method_skill_does_not_treat_fixture_as_fresh_evidence(self):
        body = read(METHOD).lower()
        self.assertIn("regression context only", body)
        self.assertIn("inspect the currently supplied lesson images", body)

    def test_pipeline_scopes_resume_and_generic_validator_capabilities(self):
        body = read(PIPELINE).lower()
        self.assertIn("use `python3 scripts/llap.py`", body)
        self.assertIn("does not automatically execute model-dependent extraction or drafting", body)
        self.assertIn("legacy schema-v1 drafts retain their lesson 15/16-specific compatibility path", body)
        self.assertIn("generic schema-v2 drafts use the approved-target manifest", body)
        self.assertIn("does not validate anki template rendering", body)
        self.assertIn("not live jira tickets", body)

    def test_existing_approved_lesson15_drafts_keep_single_target(self):
        drafts = json.loads((ROOT / "output" / "lesson-15-cloze-bilingual-drafts.json").read_text(encoding="utf8"))
        for note in drafts["notes"]:
            cloze = note["fields"]["Clozed Sentence"]
            self.assertEqual(cloze.count("{{c1::"), 1, note["target"])
            match = re.search(r"\{\{c1::(.+?)\}\}", cloze)
            self.assertIsNotNone(match, note["target"])
            for forbidden in ("/", "=", " ou "):
                self.assertNotIn(forbidden, match.group(1), note["target"])


if __name__ == "__main__":
    unittest.main()
