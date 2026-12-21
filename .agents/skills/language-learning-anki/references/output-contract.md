# Assessment output contract

New lesson assessments use schema v3 (`schemas/assessment-v3.schema.json`) and a Markdown companion. Existing schema-v2 artifacts remain valid against `schemas/assessment.schema.json` and are preserved as-is. Keep evidence and recommendations auditable.

Generate a deterministic Markdown companion from a validated JSON assessment with `python3 scripts/render_assessment.py path/to/assessment.json`. The command refuses to overwrite an existing Markdown file; use `--output` with a fresh versioned path when needed. Target approvals remain separate in the approved-target manifest. Assessment JSON stays provisional and is not edited when a learner approves selected target-direction pairs.

At minimum, include lesson id/title/language, source notes, and candidate entries. Each entry records expression, category, user familiarity, frequency estimate, register estimate, exercise relevance, recommendation, confidence, and rationale. Use `unknown` where the evidence is missing. Source notes distinguish user-provided material, direct lesson evidence, and prior assistant extraction. Mark every unapproved recommendation provisional.

Allowed values:

- familiarity in v3: `active`, `passive`, `not_known`, `unknown`, `unsure` (`not_known` is explicit learner report; `unknown` is unassessed). Schema v2 omits `not_known`.
- frequency and register: `common`, `uncommon`, `specialized`, `unknown` (register may additionally be `formal`, `informal`, `vulgar`, or `neutral`)
- exercise relevance: `explicitly_tested`, `lesson_context`, `not_seen`, `unknown`
- acquisition direction in v3: `active_recall`, `passive_recognition`, `exclude`, `undetermined`
- recommendation: `active`, `passive`, `exclude`, `review`
- confidence: `low`, `medium`, `high`

When a CLE International asterisked entry contains multiple forms, schema v3 supports a `register_annotations` array so each marked form can be recorded as informal/source-explicit without assigning that register to unmarked alternatives. Use `scripts/apply_cle_register_convention.py` to create a corrected, new assessment version; do not edit an existing assessment or carry approval to that new version implicitly.

## Note-draft contracts

- Existing schema-v1 lesson draft artifacts remain on the legacy validator path and are not migrated in place.
- New generic drafts use `schemas/anki-notes-v2.schema.json`, an approved-target manifest matching `schemas/approved-targets.schema.json`, and a note-type config matching `schemas/note-type-config.schema.json`.
- The current configured active/passive fields are in `schemas/note-types.json`. The validator runs Draft 2020-12 schemas and adds configured order and cross-artifact checks. Template rendering and linguistic quality still require review.

Generic note-draft validation command:

```bash
python3 scripts/validate_anki_notes.py output/path-to-drafts.json
```

Given a learner-authored/linguistically reviewed content JSON, an explicit approved-target manifest, and the configured note-type file, assemble a fresh versioned draft with `python3 scripts/build_note_drafts.py authored-content.json approved-targets.json --output-dir output/new-lesson`. Content must provide one intended answer and one configured field map for every approved target/direction pair. The builder orders fields from configuration, fills omitted optional/media fields with empty strings, refuses unapproved or missing pairs, and runs the generic validator before writing. It does not call an LLM, import notes, or certify linguistic quality.

The validator reads `approved_targets_file` and `note_type_config_file` relative to the draft file. `--approvals` and `--note-types` override those references. The manifest's `assessment_file` is resolved relative to the manifest and must identify the matching schema-v3 assessment.
