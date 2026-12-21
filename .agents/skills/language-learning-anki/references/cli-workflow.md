# Local workflow CLI

Start an isolated lesson session:

```bash
python3 scripts/llap.py start sessions/fr-lesson-17 \
  --lesson-id fr-lesson-17 --title "Lesson 17" --language French \
  --method "Vocabulaire Progressif du français – Avancé"
```

Inventory only the newly supplied lesson images and inspect saved state:

```bash
python3 scripts/llap.py inventory sessions/fr-lesson-17/manifest.json input/fr-lesson-17 \
  --output-dir sessions/fr-lesson-17/inventories
python3 scripts/llap.py status sessions/fr-lesson-17/manifest.json
python3 scripts/llap.py resume sessions/fr-lesson-17/manifest.json
python3 scripts/llap.py validate sessions/fr-lesson-17/manifest.json
```

After an extraction JSON has been prepared and validated, show a short diagnostic batch and record one unit response:

```bash
python3 scripts/llap.py diagnostic sessions/fr-lesson-17/manifest.json sessions/fr-lesson-17/extraction.json --batch-size 8
python3 scripts/llap.py answer sessions/fr-lesson-17/manifest.json unit-001 passive --cognate-assisted
```

The `answer` command accepts `active`, `passive`, `not_known`, `unsure`, or `unknown`. Optional corrections/comments are saved with the answer; correction history is retained. A saved response is skipped on resume.

Target approval is a separate explicit command. Prepare a JSON array of only approved pairs and provide the learner identity. This command verifies each pair is a recommended, assessment-listed direction before writing the manifest:

```json
[
  {"target": "se rendre compte de", "direction": "active_recall"},
  {"target": "perdre la tête", "direction": "passive_recognition"}
]
```

```bash
python3 scripts/llap.py approve-targets sessions/fr-lesson-17/manifest.json \
  sessions/fr-lesson-17/assessment.json sessions/fr-lesson-17/approved-pairs.json \
  --approved-by learner --output-dir sessions/fr-lesson-17/approvals
```

After generating a review draft, `review` shows the cards, `record-review` stores one `approve`, `reject`, or `request_changes` decision for a card, and `finalize-review` creates a fresh approved batch only after every card has a current approval. Any edit to the draft invalidates earlier card decisions. The source draft is never edited in place. No command imports notes into Anki.

`resume` displays the next valid workflow stage and pending decisions. It does not silently run model-dependent extraction or card authoring; the agent performs those steps using the loaded language/method skills and validates each resulting artifact.
