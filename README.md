# Language Learning to Anki

A reusable, review-first pipeline for turning textbook lesson material into personalized Anki note drafts. The workflow keeps source evidence, learner-reported familiarity, model estimates, recommendations, and approvals as separate records. Card drafts are validated and reviewed before export.

The project does not connect to an Anki collection or import cards. It exports approved notes to a text file for you to inspect and import in Anki.

## Setup

Python 3.10 or newer is recommended. From the repository root:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

On Windows PowerShell, activate the environment with `.venv\Scripts\Activate.ps1`.

Run the test suite with:

```bash
python -m unittest discover -s tests -v
```

## Workflow

Load the shared pipeline skill along with the language and textbook/method skills that match the lesson. Add lesson images locally, then use the workflow to inventory sources, extract cited learning units, ask the familiarity diagnostic, assess and approve target/direction pairs, draft notes, and review each card. The local command reference is:

```bash
python scripts/llap.py --help
```

Follow the skill instructions for the available subcommands and any model-assisted stages. No note should be exported until its target/direction is approved and its draft has passed review and validation.

## Export approved notes for Anki

Export a generic approved schema-v2 note draft to a new, versioned UTF-8 TSV:

```bash
python scripts/export_anki_text.py \
  sessions/fr-lesson-14/approved/anki-note-drafts.v2-approved.v1.json \
  --output-dir sessions/fr-lesson-14/exports
```

The command creates `anki-import.v1.tsv`; later exports create `.v2.tsv`, `.v3.tsv`, and so on without replacing earlier files. The exporter validates that the draft is approved and uses the configured note type field order. It does not access Anki.

To export only one note type, add its exact configured name:

```bash
python scripts/export_anki_text.py path/to/approved-draft.json \
  --output-dir path/to/exports \
  --note-type "Cloze Bilingual"
```

The archived Lesson 14 approved draft retains an older spelling of the passive note type. The exporter recognizes it as a compatibility alias and writes the exact configured Anki name, so you can export those notes without changing the approved JSON:

```bash
python scripts/export_anki_text.py path/to/approved-draft.json \
  --output-dir path/to/exports \
  --note-type "Cloze Bilingual Reversed"
```

### Import in Anki

1. Confirm that the note types named in the export already exist in your Anki collection and that their fields match the project configuration in `schemas/note-types.json`.
2. In Anki, choose **File → Import** and select the exported `.tsv` file.
3. Review Anki’s import preview. Check the note type, field mapping, deck, and cloze rendering before importing.
4. Import only after the preview matches your expectations.

Mixed note types use Anki’s `#notetype column:1` text-import header, supported by Anki 2.1.54 and later. With an older Anki version, export each note type separately using `--note-type`. See the [Anki text-file import manual](https://docs.ankiweb.net/importing/text-files.html) for current import behavior.

## Local lesson data

The `.gitignore` excludes `input/`, `output/`, and `sessions/`, which may contain textbook scans, learner responses, approvals, and generated cards. Keep those files local by default. The `examples/` directory is not ignored and can hold intentionally curated, shareable examples.
