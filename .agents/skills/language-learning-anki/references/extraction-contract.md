# Evidence-linked extraction contract

New lesson extraction artifacts use `schemas/lesson-extraction.schema.json`. Keep extraction separate from later linguistic assessment: a candidate records an attested form, unit type, visible construction, source-presence claim, exercise-evidence state, and one or more citations. Each citation carries an inventory `source_id`, the inspected printed page when visible, a precise location, evidence kind, and a short transcription of observed source text.

Use `explicitly_tested` only when an inspected exercise prompt or answer directly supports the claim that the unit is tested. A vocabulary list, boldface, or lesson example may support source presence or lesson context, but cannot by itself establish exercise testing. Never infer an answer key. Keep model-suggested candidates, glosses, contexts, and constructions in the separate `suggestions` array with provenance and rationale; do not attach source citations to those suggestions as if the source contained them.

Validate an extraction against its inventory:

```bash
python3 scripts/validate_extraction.py path/to/extraction.json
```

`inventory_file` is resolved relative to the extraction file. Pass `--inventory path/to/inventory.json` to override it. Validation checks the JSON Schema, unique unit IDs, source-ID membership, inspected source status for verified claims, page-number agreement, and the inspected exercise evidence required for `explicitly_tested`. It cannot prove that a transcription is accurate or that the cited page visually supports the claim; the source remains available for linguistic review.
