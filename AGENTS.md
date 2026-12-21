# Language-learning Anki project

Use `.agents/skills/language-learning-anki/SKILL.md` for the project workflow.

This project performs lesson analysis and structured vocabulary assessment. After explicit user approval of target directions, generate reviewable active-recall and/or passive-recognition note drafts as a separate stage, but never import notes or access an Anki collection. Load the shared pipeline skill together with the selected target-language and textbook/method skill. Do not install dependencies ad hoc into shared/system Python or modify an Obsidian vault. Declare runtime dependencies in `requirements.txt` and use an isolated virtual environment for setup. Preserve supplied note type and field names exactly. Treat prior assistant recommendations as provisional until the user approves them. Keep source evidence, user-reported familiarity, and model estimates distinct; never invent missing metadata or knowledge.

Use progressive disclosure: consult the shared pipeline skill, then the selected language/method skills and only relevant references. Validate assessments with `python3 scripts/validate_assessment.py <file>`. Validate legacy note drafts with `python3 scripts/validate_anki_notes.py <file>`; generic schema-v2 drafts use their approved-target manifest and note-type config references (or the matching CLI overrides).

Create a local lesson manifest with `python3 scripts/workflow_state.py init <manifest-path> --lesson-id ... --title ... --language ... --method ...`; inspect saved stages with `python3 scripts/workflow_state.py status <manifest-path>`. Workflow code should use `scripts.workflow_state` helpers to persist learner answers, source hashes, stage dependencies, and new artifact versions.

Validate evidence-linked extraction JSON with `python3 scripts/validate_extraction.py <file>`; its inventory reference is relative to the extraction file unless `--inventory` is supplied.

Prepare a short unresolved familiarity batch with `scripts.diagnostic.prepare_batch(extraction, manifest, batch_size=8)` and save one response per unit with `scripts.diagnostic.record_diagnostic_answer(...)`. Explicit saved answers are skipped on resume; corrections remain in `answer_history`.

Assemble new note drafts from reviewed content with `python3 scripts/build_note_drafts.py <authored-content.json> <approved-targets.json> --output-dir <new-output-dir>`. Drafts are versioned and remain awaiting user review; no command imports them into Anki.

The combined workflow CLI is `python3 scripts/llap.py`: `start`, `inventory`, `status`, `resume`, `validate`, `diagnostic`, `answer`, `approve-targets`, `review`, `record-review`, and `finalize-review`. `resume` reports the next stage but does not run model-dependent extraction or drafting automatically. `finalize-review` writes a new approved JSON version after every card has a recorded approve decision. No command connects to or imports into Anki.
