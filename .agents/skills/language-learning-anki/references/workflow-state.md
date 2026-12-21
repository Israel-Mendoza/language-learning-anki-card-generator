# Workflow state and artifact preservation

Each new lesson uses a local JSON manifest, for example `sessions/fr-lesson-17/manifest.json`. Do not initialize a manifest inside an existing lesson folder if that path already exists; `init` refuses to replace it.

Create and inspect a manifest:

```bash
python3 scripts/workflow_state.py init sessions/fr-lesson-17/manifest.json \
  --lesson-id fr-lesson-17 --title "Lesson 17" --language French \
  --method "Vocabulaire Progressif du français – Avancé"
python3 scripts/workflow_state.py status sessions/fr-lesson-17/manifest.json
```

The manifest shape is defined by `schemas/workflow-manifest.schema.json`. `scripts/workflow_state.py` provides deterministic helpers for source fingerprinting, saving learner answers, preserving corrections in answer history, recording pending questions/target decisions/drafts/validation/approval records, and recording stage artifacts with output and dependency hashes. Atomic JSON replacement leaves the previous manifest in place if a write fails. Stage dependency changes or output edits mark a saved stage invalidated and `invalidation_reasons` names the change. When the same dependency hashes and output hash remain, the stage is reusable.

Use `publish_versioned(source, output_dir, stem)` when an artifact needs a new published version. It creates `stem.v1.ext`, `stem.v2.ext`, and so on with exclusive creation; it never replaces an existing file, including one that has been approved. Record the resulting path and approval version in the manifest. Do not write into existing Lesson 15/16 artifacts.

The helpers are available to workflow code, while the CLI currently exposes only manifest initialization and status. LLAP-10 will connect the whole pipeline to those helpers and provide start/resume/review commands. No Anki or Obsidian access is involved.
