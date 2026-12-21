# Assessment schema migration

Lesson 15 JSON and initial example remain unchanged v1 benchmarks. `--legacy` reports limitations without certifying evidence. Do not synthesize citations or infer page evidence from prior assistant summaries. Migration requires original inspectable lesson pages and a fresh v2 assessment. The v2 validator enforces explicit exercise citations, source consistency, separated dimensions, rationale, review reasons, frame requirements, and report counts.


## Schema v3 additions

New assessments use `schemas/assessment-v3.schema.json`. Schema v3 adds an explicit `not_known` familiarity value and distinguishes `active_recall` / `passive_recognition` in `acquisition_direction`. Schema-v2 artifacts remain readable and unchanged; validation selects the contract from `schema_version`. Do not infer or backfill `not_known` when migrating older records.
