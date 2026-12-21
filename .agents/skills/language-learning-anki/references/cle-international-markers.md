# CLE International source markers

**Learner-provided publisher convention:** In *Vocabulaire Progressif du français* and other CLE International books, an asterisk attached to vocabulary marks that vocabulary as colloquial. Apply this as a known publisher convention; do not ask the learner to decode the marker again when the source is a CLE International book.

## Capture and assess the marker

- Keep the visible `*` in the source transcription or citation evidence so the page evidence remains auditable. Treat it as editorial metadata, not as part of the French lexical form or card answer.
- Mark only the starred expression as colloquial. In the assessment register field, use the existing `informal` value with `basis: source_explicit`, and explain that the visible CLE asterisk denotes colloquial usage under the learner-provided convention. Record the convention in `source_notes`; do not label it a model estimate or say its meaning is unknown.
- The marker means colloquial/informal. It does **not** by itself mean vulgar, offensive, or sexually explicit. Preserve vulgarity only when the expression's actual meaning/register warrants it.
- If one line groups starred and unstarred alternatives, do not assign one register to the whole bundle. Split them into separate learning units when they have distinct lexical value, or retain per-expression marker/register annotations until they are split. Never transfer a star's status to adjacent unstarred synonyms.
- Do not guess missing footnote wording. The marker's colloquial meaning is known from the learner-provided convention even if a separate footnote legend is not present in the supplied images.

## Lesson 14 audit observation

The saved Lesson 14 assessment records several starred forms as `unknown` or `informal` with `basis: model_estimate` and says the asterisk meaning is unconfirmed. That rationale conflicts with the convention above. It also groups marked and unmarked alternatives in entries such as `extraordinaire / génial* / super*`, `un échec / un four*`, and `ça m'ennuie / ça m'embête*`. Preserve the existing approved draft and assessment artifacts as historical versions; apply the correction to future extraction/assessment runs or a separately versioned assessment if the learner requests that update.

For an existing schema-v3 assessment, `scripts/apply_cle_register_convention.py <assessment.json> --output-dir <new-version-directory>` writes a new JSON/Markdown assessment pair without overwriting the original. It annotates each slash-separated form independently and leaves recommendation counts and target decisions unchanged. Existing target approvals remain linked to their original assessment; any future card drafting from the corrected assessment still needs an explicit matching approved-target manifest.
