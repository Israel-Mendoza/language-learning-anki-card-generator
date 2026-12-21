# Assessment output contract

New lesson assessments use schema v3 (`schemas/assessment-v3.schema.json`) and a Markdown companion. Existing schema-v2 artifacts remain valid against `schemas/assessment.schema.json` and are preserved as-is. Keep evidence and recommendations auditable.

At minimum, include lesson id/title/language, source notes, and candidate entries. Each entry records expression, category, user familiarity, frequency estimate, register estimate, exercise relevance, recommendation, confidence, and rationale. Use `unknown` where the evidence is missing. Source notes distinguish user-provided material, direct lesson evidence, and prior assistant extraction. Mark every unapproved recommendation provisional.

Allowed values:

- familiarity in v3: `active`, `passive`, `not_known`, `unknown`, `unsure` (`not_known` is explicit learner report; `unknown` is unassessed). Schema v2 omits `not_known`.
- frequency and register: `common`, `uncommon`, `specialized`, `unknown` (register may additionally be `formal`, `informal`, `vulgar`, or `neutral`)
- exercise relevance: `explicitly_tested`, `lesson_context`, `not_seen`, `unknown`
- acquisition direction in v3: `active_recall`, `passive_recognition`, `exclude`, `undetermined`
- recommendation: `active`, `passive`, `exclude`, `review`
- confidence: `low`, `medium`, `high`
