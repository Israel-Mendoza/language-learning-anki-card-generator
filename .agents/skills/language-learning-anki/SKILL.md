---
name: language-learning-anki
description: Run the reusable lesson-image to personalized Anki-draft workflow. Pair this skill with the selected target-language skill and textbook or learning-method skill; never import notes.
---

# Language-learning to Anki pipeline

This is the shared workflow skill. It owns evidence, learner diagnostics, target decisions, approval boundaries, artifact handling, and quality gates. It does not define one language's grammar or one textbook's page conventions.

## Select the skill bundle

For each lesson, load:

1. this shared pipeline skill;
2. one skill for the target language; and
3. the matching textbook/learning-method skill (or skills, if the lesson combines methods).

Confirm the lesson, target language, and method from the user's request and supplied pages. Ask only if the combination is ambiguous or unsupported. Method-specific guidance can describe page conventions, but cannot override evidence, approval, preservation, or one-target rules in this skill. Language-specific guidance cannot override the learner's stated regional variety or note configuration.

The current bundle is French + *Vocabulaire Progressif du français – Avancé*. The repository also has Lesson 15/16 artifacts for regression, not as substitutes for newly supplied page evidence.

Before sending lesson images, extracted text, or learner data to an external model provider, disclose the transfer and follow the learner's configured provider policy. Use deterministic tools for mechanical work such as counts and validation.

## Evidence and extraction

- Inventory all supplied sources before assessment with `scripts/inventory_sources.py`; record stable source IDs, type, page/order when inspectable, and verification/readability status. Treat filename sequence findings as hints and printed-page numbers as unknown until visually inspected.
- Inspect every supplied page before extracting. Record missing, cut-off, blurred, or unreadable material as a gap. Never reconstruct, substitute, or search for absent pages as if they were supplied evidence.
- Extract only learning units supported by inspectable source content and record page/section/exercise/item citations. Separate page-supported items from model-suggested supplements, glosses, and generated contexts.
- Store new lesson candidates using `schemas/lesson-extraction.schema.json` and validate source IDs, inspected pages, and exercise evidence with `scripts/validate_extraction.py` before linguistic assessment.
- Distinguish lesson presence, exercise context, and explicit exercise testing. `explicitly_tested` requires a citation containing source ID, precise location, and observed evidence. Bold/highlighted/listed content alone is not proof that an item was tested. Do not invent answer keys.
- Keep source evidence, user-reported knowledge, model estimates, and recommendations separate. `unknown` means unassessed, not unfamiliar.

## Learner diagnostic

After extracting and checking exercise evidence, ask about familiarity before finalizing the acquisition decision. Use `references/diagnostic-template.md`.
Use `scripts.diagnostic.prepare_batch` to skip items with saved learner answers and keep unresolved questions in short, resumable batches. Record answers through `scripts.diagnostic.record_diagnostic_answer`, one unit at a time.

- Use quick per-learning-unit choices: `active` (can produce), `passive` (recognizes/understands), `not_known` (explicitly does not know it), `unsure`, or blank/`unknown` (not assessed).
- Ask only for items whose familiarity is not reliably established by the learner's own saved answers or current response. Make answers easy to give in a compact list or toggle-style interface; do not demand comments for every item. If many candidates need answers, present them in short batches rather than silently dropping unresolved items.
- Group visually when useful, but retain one answer per unit. Never expand a family-level answer to each member without confirmation.
- Show the exact source location beside every item in the diagnostic (source ID, printed page, and section/exercise/item when visible). A general statement that citations exist does not replace per-item citations in the learner-facing list.
- Preserve the learner's answers and corrections as reported. Ask whether recognition is cognate-assisted only when it would affect a decision; keep that qualifier separate.
- Never infer knowledge from nationality, native language, cognate transparency, exercise performance, or model confidence.

Assessment schema v3 represents `active`, `passive`, `not_known`, `unsure`, and `unknown` separately. Legacy schema v2 cannot represent `not_known`; preserve existing v2 artifacts and use v3 for new assessments. Never collapse an explicit `not_known` response into `unknown`.

## Assessment and target decisions

Assess source presence, exercise evidence, familiarity, frequency, register, learner utility, production gap, acquisition direction, and recommendation independently. Frequency/register values other than `unknown` need a rationale and evidence basis; label model estimates. Exercise evidence may raise relevance but cannot determine acquisition direction by itself.

Classify each learning unit (lexeme, fixed expression, frame, collocation, or other) and preserve the exact grammatical construction where relevant. Distinguish near-synonyms instead of treating them as interchangeable. For a contrast group, select at most one initial active-recall target unless separate cards have genuinely distinct, unambiguous contexts and each target is independently valuable.

Keep two concepts separate:

- **Familiarity:** what the learner reports knowing (`active`, `passive`, `not_known`, `unsure`, `unknown`).
- **Acquisition direction:** what the agent recommends studying (`active_recall`, `passive_recognition`, `exclude`, or `review`).

The learner's familiarity does not mechanically dictate the recommendation. The learner approves the target set and the direction before drafting. A recommendation or a general assessment approval is not target approval unless the action clearly includes those targets. Keep assessment recommendations provisional and render the Markdown companion from validated JSON with `scripts/render_assessment.py`; record target-direction approvals separately in an approved-target manifest.

## Note drafting

Draft only explicitly approved targets and directions. Each card must have one lexical retrieval target and one intended answer. Do not include alternatives, synonym lists, or multiple possible answers in the cloze. If more than one answer could reasonably fit, make separate cards with different examples and contexts that disambiguate each answer.

Use the learner's selected note type and exact field names/order from `references/anki-note-types.md`. Legacy schema-v1 drafts retain their Lesson 15/16-specific compatibility path. Generic schema-v2 drafts use the approved-target manifest and `schemas/note-types.json`; the validator checks assessment membership/direction, configured field order, required values, cloze mechanics, one-answer markers, and lifecycle. It does not validate Anki template rendering or linguistic naturalness. The validator runs the configured Draft 2020-12 JSON Schemas and adds cross-artifact contract checks. Only configured note types can be structurally validated. For the initial French/Mexican Spanish configuration:

- Active recall: **Cloze Bilingual**, one target-language form prompted by a natural, meaning-aligned Mexican Spanish cue and target-language context.
- Passive recognition: **Cloze Bilingual Reversed** where the supplied template supports the direction; show the target-language expression/context and cloze its Mexican Spanish meaning so the learner recognizes meaning without being required to produce the target-language expression. Preserve the exact configured note type name and fields. `Clozed Bilingual Reversed` is a compatibility alias for the previously approved Lesson 14 artifact only; use the canonical name for new drafts and Anki exports.

Once note content has been linguistically reviewed, assemble it with `scripts/build_note_drafts.py`. Provide exactly one authored card with a single intended answer for every approved target/direction pair. The tool only assembles and validates content; it does not call an LLM or import to Anki.

Do not assume card rendering from a note type's name. If template behavior is unknown, flag it and ask for the supplied template/configuration before promising the review direction. Keep media fields empty without reliable user-provided assets. Do not fabricate pronunciation or media.

Spanish cues/translations must be natural Mexican Spanish. Use colloquial or vulgar vocabulary when it is relevant to the meaning/register; do not euphemize it or sanitize a meaningful distinction. Do not add vulgarity gratuitously. If source expression/register is uncertain, label the uncertainty or ask a focused question.

For every target-language skill, check grammatical frame, argument structure, preposition, pronominal form, tense/aspect, agreement, register, and naturalness as relevant. Ensure Spanish and target-language sentences describe the same situation and nuance. Do not explain the deleted answer in the surrounding target-language sentence.

## Validation, approval, and preservation

- Run the assessment and note validators and relevant tests when the matching artifacts/code are part of the task. Deterministic validation proves structure and configured editorial constraints, not linguistic quality.
- Keep linguistic review separate from structural validation. Present unresolved language or ambiguity issues for review.
- Keep assessment recommendations, approved target directions, draft lifecycle, and future import state distinct.
- Preserve supplied and approved artifacts. Never silently overwrite an approved artifact; create a new version or record explicit replacement authorization.
- The current product scope never connects to Anki, imports notes, accesses an Anki collection, or modifies an Obsidian vault.
- Local manifests persist source fingerprints, learner answers, stage output/config/dependency hashes and artifact references with atomic JSON replacement. `stage_status` reports reusable, pending or invalidated work; `invalidation_reasons` identifies changed inputs. `publish_versioned` always writes a fresh artifact version. The CLI reports the next action and validates recorded artifacts; it does not automatically execute model-dependent extraction or drafting.
- Use `python3 scripts/llap.py` for the combined start/inventory/status/resume/validate/diagnostic/answer/target-approval/card-review flow. Resume reports the next stage and does not invoke model-dependent extraction or drafting automatically. Keep the user in the loop for every learner decision and review.
- Treat Lessons 15/16 artifacts as read-only regression/reference material. Do not offer to reprocess them or generate more lesson-specific cards by default. If the learner independently requests review, keep approved files unchanged. Generic draft structure can be validated, but template rendering and linguistic quality still need human review.
- `BACKLOG.md` contains planning IDs, not live Jira tickets or authoritative issue statuses. Describe entries as planned work unless a separate status source is provided.

## References

- For per-item diagnostic layout and response meanings, use `references/diagnostic-template.md`.
- For exact existing note names/field order, use `references/anki-note-types.md`.
- For local manifest and stage versioning mechanics, use `references/workflow-state.md`.
- For image inventory and sequence/duplicate flags, use `references/source-inventory.md`.
- For publisher conventions, inspect the selected method skill's `publisher` metadata. If it is CLE International, use `references/cle-international-markers.md`; carry that reference into any future CLE International method skill.
- For candidate evidence and extraction validation, use `references/extraction-contract.md`.
- For CLI command examples and approval/review boundaries, use `references/cli-workflow.md`.
- For new assessment JSON use `schemas/assessment-v3.schema.json`; preserve legacy v2 JSON against `schemas/assessment.schema.json`. Read `references/output-contract.md` and `references/migration-v2.md` for version-specific requirements.
- For the historical Lesson 15 familiarity sample, use `references/lesson-15-benchmark.md`; treat it as a benchmark, not fresh source evidence.
- For v1 legacy limitations, use `references/migration-v2.md`.
