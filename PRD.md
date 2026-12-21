# Product Requirements Document

## Language Learning to Anki Pipeline

**Version:** 1.2  
**Status:** Refined product definition  
**Primary interface:** Deep Code CLI  
**Primary user:** A self-directed language learner using textbook lessons and Anki  
**Primary outcome:** A reviewed, personalized batch of Anki-ready note drafts  
**MVP import policy:** No direct Anki import

---

## 1. Product vision

### North star

The learner launches Deep Code, selects the relevant language and learning-method skills, supplies textbook lesson images, answers a quick per-item familiarity diagnostic when needed, and receives high-quality Anki cards ready for approval. Cards use Mexican Spanish for Spanish cues and translations.

The product is the reusable, resumable pipeline. Cards from any one lesson are outputs and regression fixtures, not the product itself.

### Product promise

The agent handles source inspection, candidate extraction, evidence tracking, assessment, target selection, drafting, and deterministic checks. It asks the learner for knowledge or decisions that cannot be inferred safely. It presents uncertain claims as uncertain and keeps approval in the learner's hands.

“Images in, cards out” describes the desired experience; it does not permit fabricated source content, silent assumptions, or skipping review gates.

### Product principles

- Optimize for learning value and accuracy, not card volume.
- Keep source evidence, learner reports, model estimates, and decisions distinguishable.
- Use deterministic code for validation, state, file management, and other mechanical work.
- Use language models only where interpretation or language generation adds value.
- Preserve inputs and approved outputs; never silently overwrite them.
- Minimize learner interaction without hiding material uncertainty.
- Keep the initial product local-first and small.

---

## 2. Problem and product outcome

Turning textbook pages into useful spaced-repetition material requires extracting content, evaluating learning value, accounting for existing knowledge, writing natural examples, checking translations, and fitting notes to an existing Anki setup. Today these steps require repeated prompting and manual coordination.

The pipeline should replace that coordination with one guided CLI workflow and reusable artifacts. A successful run yields an auditable assessment and an approval-ready note batch, with the source images and learner decisions preserved for later resumption.

The MVP ends at learner approval of exportable note drafts. Direct import is a later, separately authorized capability.

---

## 3. Goals and non-goals

### Goals

1. Process a lesson from multiple supplied images without requiring manual transcription.
2. Preserve source identity and page-level evidence for extracted candidates.
3. Select useful targets using learner knowledge and stated goals.
4. Ask a concise diagnostic only when missing learner information could change the selection.
5. Draft natural, useful notes in the learner's configured note type.
6. Validate artifacts deterministically and expose linguistic-review responsibilities clearly.
7. Resume an interrupted lesson without losing decisions or needlessly repeating completed work.
8. Reuse the same workflow across lessons and, subject to configuration, languages.
9. Avoid paid model calls for tasks deterministic code can perform.

### Non-goals for MVP

- Replacing the textbook, teaching a complete course, or comprehensively testing proficiency.
- Generating a card for every item on a page.
- Automatically importing notes into Anki or connecting to AnkiConnect.
- Reading an Anki collection or modifying an Obsidian vault.
- A web application, hosted service, cloud database, or dedicated server.
- Guaranteeing fully autonomous linguistic correctness without review.
- Supporting every document format before image and PDF handling are reliable.
- Automatically inferring learner knowledge from native language, nationality, cognates, or exercise performance.

---

## 4. Users and assumptions

### Primary user

A self-directed learner who studies with structured material, uses Anki, has existing knowledge in the target language, and is comfortable using a CLI-based agent.

### Supported variation

The workflow must not assume a beginner, a specific target language, or that lesson vocabulary is new. The initial configuration is a Mexican Spanish speaker studying French with Progressive-series materials; German and Assimil El alemán are future supported combinations. Target language, source language/variety, learning goals, note type, and relevant preferences should be supplied or stored as explicit learner configuration. The initial learner profile uses Mexican Spanish as the source/cue variety, including natural colloquial and vulgar vocabulary when relevant.

### Skill composition and initial combinations

Skills are reusable, composable units rather than one duplicated workflow per book. The agent loads:

- a **shared pipeline skill** for intake, provenance, diagnostic, assessment, approval, note generation, validation, and resumption;
- a **language skill** for target-language grammar, constructions, usage, and language-specific review checks; and
- a **method/textbook skill** for the book's lesson layout, exercise conventions, extraction priorities, and source-location conventions.

The learner can select one or more matching method skills for a lesson. A method skill must not override the shared provenance, approval, or one-target rules. If the selected combination is ambiguous or unsupported, the agent must state the assumption or ask which skill applies.

Initial French combinations include *Vocabulaire Progressif du français – Avancé*. Planned additions include *Vocabulaire Progressif du français – Perfectionnement* and *Communication Progressive du français – Avancé/Perfectionnement*. German and *Assimil El alemán* are an example of a later language/method combination. Book titles, levels, and language support are configuration/skill content, not hardcoded pipeline branches.

### External model use

The workflow may use a configured LLM for image interpretation, linguistic analysis, or drafting. The learner selects or confirms a skill bundle composed of a shared pipeline skill, a target-language skill, and one or more learning-method/textbook skills. Model and provider must be configurable. Before sending lesson content or learner data to an external provider, the CLI must disclose that transfer and follow the user's configured provider policy. Deterministic stages must work without a model call.

---

## 5. Core learner journey

1. Start a lesson or resume a named lesson in the CLI.
2. Supply images (and, when supported, a PDF).
3. The pipeline inventories sources, checks readability and apparent page order, and reports missing or ambiguous material.
4. It extracts page-supported candidate learning units with citations and separates any optional model-suggested supplements.
5. It analyzes exercise evidence and independently assesses relevant dimensions.
6. It uses persisted learner profile and history where available, then presents a fast per-item toggle diagnostic for candidates whose familiarity is not reliably known. The learner marks active, passive, or not known; unsure and unanswered remain available without being converted to a knowledge claim.
7. It recommends active, passive, exclude, or review and explains material uncertainty.
8. After learner approval of active targets, it creates note drafts.
9. It runs deterministic validation and presents the batch for linguistic and learner review.
10. The learner accepts, rejects, or requests changes. The accepted artifacts are retained and marked ready for future import.

The CLI should present the next useful action rather than require the learner to manually orchestrate internal stages.

---

## 6. Functional requirements

### FR-01 — Lesson intake and source inventory

The system shall accept multiple common image files for one lesson. PDF support may follow once reliable page conversion is available.

For each source, record a stable source ID, original path, media type, ordering/page metadata when known, and inspection status. Preserve supplied files. Detect exact duplicate files and flag likely missing, duplicated, out-of-order, unreadable, blurred, or cut-off pages where evidence permits. Do not infer a missing page's contents. Ask for clarification only when a gap materially blocks reliable processing.

### FR-02 — Extraction and provenance

Extract candidate lexemes, fixed expressions, collocations, and grammatical frames that are supported by inspectable sources. Each candidate must retain source ID and location (page and section/exercise/item when visible) plus concise observed evidence.

Keep textbook-supported items separate from model-suggested additions, generated examples, and prior assistant material. Mark source gaps explicitly. Bold text or a vocabulary-list appearance is not, by itself, proof of exercise testing. Do not invent textbook wording, answers, locations, or citations.

### FR-03 — Exercise evidence and linguistic assessment

For each candidate, record exercise evidence as `explicitly_tested`, `lesson_context`, `not_seen`, or `unknown`. `explicitly_tested` requires a concrete, inspectable citation; exercise evidence alone cannot determine acquisition direction.

Keep these assessment dimensions separate: source presence, familiarity, frequency, register, learner utility, production gap, acquisition direction, and recommendation. Every non-unknown estimate must identify its basis and rationale. Model estimates must never be presented as verified corpus or dictionary findings.

Classify the learning unit (for example, lexeme, fixed expression, collocation, or construction) and record the exact grammatical frame, including prepositions and pronominal forms where relevant. Distinguish near-synonyms by meaning, construction, and register where useful.

### FR-04 — Learner profile and personalization

Persist only explicit learner-provided profile data and decisions. Relevant data may include language pair, proficiency as reported, goals, preferences, confirmed familiarity, prior accepted/rejected targets, and approved note configuration.

Never infer familiarity from nationality, native language, cognate transparency, model confidence, or exercise performance. Keep user-reported information distinct from model estimates and provenance. Do not claim to have checked existing Anki notes unless an explicitly authorized integration exists.

### FR-05 — Minimal diagnostic

Ask only when an unresolved answer is likely to change target selection, card design, or a material linguistic decision. Use one toggle per learning unit; group related units visually where helpful, but do not assign a group-level rating to each member without learner confirmation. Use persisted, confirmed knowledge to skip repeated questions. Ask only when the learner profile does not reliably settle familiarity, and make it easy to move through the remaining items quickly.

Provide quick per-item choices: `active` (can produce), `passive` (recognizes/understands), and `not known` (learner confirms they do not know it). Also support `unsure` and blank/`unknown` (not assessed). Keep `not known` distinct from `unknown`. Allow corrections and comments. Ask whether recognition is cognate-assisted only when that distinction matters; store it separately from the familiarity rating. Preserve the response verbatim. `unknown` means unassessed, not unfamiliar.

### FR-06 — Target selection and approval gate

Recommend `active`, `passive`, `exclude`, or `review`. Consider learner knowledge and goals alongside utility, source support, frequency, register, construction value, redundancy, and uncertainty. Exercise appearance may affect relevance but cannot alone promote a target.

Recommendations remain provisional until the learner approves the target set. After that decision, the learner can authorize active-recall targets, passive-recognition targets, or both. Draft only for explicitly authorized targets. Familiarity (`active`, `passive`, `not known`, `unsure`, `unknown`) is a learner knowledge report; it does not mechanically dictate card direction. The pipeline recommends whether to acquire a unit through active recall or passive recognition, and the learner approves that target/direction. Selecting a recommendation or approving the assessment as a whole must not be mistaken for target approval unless the learner's action clearly covers those targets.

**One lexical target per card:** Every card has one clear retrieval target. Near-synonyms and alternatives must not be bundled as multi-answer clozes or listed as acceptable answers. Each card has one intended answer. If a prompt could reasonably accept multiple answers, create separate cards with distinct examples and contexts that make each target unambiguous. Assess related expressions together if useful, then select one production target or create separate, independently unambiguous cards. Notes must not smuggle additional acquisition targets into the card.

### FR-07 — Note drafting

The MVP shall support the learner's configured active and passive note types and exact field names/order. Spanish cues and translations must use natural Mexican Spanish, including colloquial or vulgar vocabulary when that meaning/register is relevant. Do not euphemize vulgar source material or sanitize a meaningful register distinction; do not add vulgarity where it is not called for.

- **Cloze Bilingual** (active recall), fields in exact order: `Spanish Sentence`, `Clozed Sentence`, `Pronunciation`, `Image`, `Notes`, `Audio`.
- **Clozed Bilingual Reversed** (passive recognition, where the supplied template supports this direction), fields in exact order: `Original Sentence`, `Clozed Sentence - Spanish`, `Pronunciation`, `Image`, `Notes`, `Audio`.

Use the learner's supplied templates/field definitions as the source of truth. Do not assume a note type's display behavior from its name alone; if the template is unavailable, flag the direction for configuration or review.

Field configuration must be data, not lesson-specific validator code. Leave media fields empty without reliable user-provided assets; do not fabricate media or pronunciation.

Each draft must use a natural, meaning-aligned Mexican Spanish cue and target-language context, provide enough context for one unambiguous answer, and test the approved construction. Active-recall cards cue the target-language form from Mexican Spanish/context. Passive-recognition cards should test recognition and meaning rather than require unaided production; use Clozed Bilingual Reversed (or an equivalent verified template) to cloze the Mexican Spanish meaning while showing the target-language expression. The draft must not redundantly explain the deleted target in the sentence. Language variety and register preferences must be explicit or clearly labeled assumptions.

### FR-08 — Quality assurance

**Deterministic checks:** schema conformance; required fields and exact configured order; cloze syntax and exactly one deletion; target membership in the approved target set; duplicate detection; count reconciliation; artifact references; approval and lifecycle consistency; source citation shape and reference integrity.

**Linguistic review:** grammar, idiomaticity, translation, semantics, register, construction, context sufficiency, and target ambiguity. Code validation must not be described as proof of linguistic quality. The learner must see unresolved review items and be able to request edits before approval.

### FR-09 — Review, approval, and preservation

Present notes individually and as a batch. The learner can approve/reject a note, request changes, or approve the batch. Record who/what approved, when, which artifact version/targets were reviewed, and the decision. Distinguish target authorization, draft review status, and future import status.

Never overwrite an approved artifact in place. Save a new version or require an explicit, recorded replacement action. Rejected drafts and learner corrections must remain available in the lesson history. No import occurs in the MVP.

### FR-10 — Persistent state and resumption

Persist a local lesson manifest and stage artifacts so the workflow can resume after interruption. State must track source inventory, extraction version, assessment, diagnostic answers, target decisions, draft version, validation result, and approval decisions.

Record model/provider and prompt/config version when a model call contributes to an artifact. Reuse unchanged stage outputs; invalidate and rerun only dependent stages when inputs or relevant configuration change. Never silently replace learner answers or approved outputs.

### FR-11 — CLI orchestration

Provide commands or agent actions to start, inspect status, resume, validate, and review a lesson. The interface must identify missing required input, current stage, pending learner decisions, and the next available action. Routine deterministic processing should not require a model call. Avoid exposing implementation details unless they help the learner make a decision.

### FR-12 — Future Anki integration

Direct Anki/AnkiConnect integration is out of MVP scope. A future phase may import only explicitly approved notes, detect duplicates, record returned note IDs, verify outcomes, and retain an import log. It must require explicit authorization and be idempotent or safely recoverable after partial failure.

---

## 7. Non-functional requirements

- **Local-first:** Inputs, learner data, workflow state, and artifacts are local by default. External model transfer is disclosed and provider-configurable.
- **Reliability:** Do not silently corrupt, lose, or overwrite input, learner decisions, or approved artifacts.
- **Cost efficiency:** Cache stage outputs by relevant input/config version; do not call an LLM for schema checks, counts, or file operations.
- **Portability:** Keep language-specific and note-type details in configuration where practical; avoid platform-specific assumptions beyond the initial CLI environment.
- **Maintainability:** Small components with explicit inputs/outputs, minimal dependencies, and tests around contracts and transitions.
- **Auditability:** Every recommendation and generated card can be traced to its supporting evidence, learner input, approved target, and artifact version.
- **Failure handling:** Interrupted or failed work leaves the last valid state usable and reports what needs retrying.

---

## 8. MVP boundary and release criteria

The MVP is complete when a learner can use one CLI workflow to process a new lesson of images, complete any necessary diagnostic, approve targets and their active-recall/passive-recognition directions, receive validated drafts for both directions, review/approve them, and resume the workflow after interruption. The process must not require editing lesson-specific code or manually coordinating separate tools.

The MVP produces exportable, approval-ready files for active recall and passive recognition. Import into Anki, existing-collection lookup, broad document-format support, and automatic proficiency testing are not release blockers.

---

## 9. Acceptance criteria

- **AC-01 Intake:** Multiple images can be attached to a lesson and inventoried without transcription; original files remain unchanged.
- **AC-02 Gaps:** Missing/unreadable pages are reported; unsupported content is never reconstructed as source evidence.
- **AC-03 Provenance:** Every page-supported candidate has a source reference and location; generated additions are separately labeled.
- **AC-04 Assessment:** Evidence, familiarity, estimates, utility, production gap, and recommendation are represented distinctly; explicit-test claims require citations.
- **AC-05 Personalization:** Learner responses are preserved verbatim and never inferred from cognates or model estimates.
- **AC-06 Diagnostic:** The learner can quickly mark each relevant learning unit active, passive, or not known. Unsure/blank remain distinct; confirmed history avoids repeated questions; group ratings are not silently expanded.
- **AC-06a Skill composition:** A lesson can be run with the shared pipeline skill plus a selected language skill and method/textbook skill. Adding a supported book or language requires skill/configuration work, not lesson-specific orchestration code.
- **AC-07 Approval gate:** No note is drafted for a target lacking explicit approval of its active-recall or passive-recognition direction.
- **AC-08 Card structure:** Drafts match configured field names/order and pass actual schema validation; each card contains exactly one valid cloze deletion and one approved target. Active recall uses the active note direction; passive recognition uses a verified reversed cloze or equivalent that does not require unaided target-language production.
- **AC-08a Mexican Spanish:** All Spanish cues/translations are natural Mexican Spanish; relevant colloquial/vulgar register is preserved without euphemism, and vulgarity is not added gratuitously.
- **AC-08b Single answer:** Every card has one intended answer. Any prompt with multiple plausible answers is split into distinct cards with different, disambiguating contexts.
- **AC-09 Quality transparency:** Deterministic validation and linguistic review are reported separately; unresolved linguistic issues are visible before learner approval.
- **AC-10 Preservation:** Approved artifacts are immutable by default; replacement creates a new version or records explicit authorization.
- **AC-11 Resumption:** A forced interruption can resume without losing decisions and without repeating unchanged completed stages/model calls.
- **AC-12 Reuse:** A new fixture lesson runs through the same workflow without lesson-specific code changes.
- **AC-13 CLI completion:** Starting, resuming, and reviewing a lesson can be completed in the CLI without switching to another conversational product.
- **AC-14 Import boundary:** MVP does not connect to Anki or import notes.

---

## 10. Measures of success

Measure the product across representative new lessons, not only the existing Lesson 15/16 artifacts.

- **Lesson completion:** Share of lessons with supplied sources that reach an approved draft batch; record blocked reasons separately.
- **Learner effort:** Number of prompts and time needed for diagnostic and review. Minimize while preserving required decisions.
- **Acceptance rate:** Share of cards accepted unchanged and share requiring substantial edits.
- **Linguistic quality:** Share passing human review; record material errors separately from stylistic edits.
- **Evidence quality:** Share of page-supported candidates with valid, resolvable citations; zero fabricated source claims.
- **Reliability:** Successful resume rate after simulated interruption; zero silent loss or overwrite of approved artifacts.
- **Efficiency:** Model calls/tokens by stage and repeated calls avoided through resume/cache behavior.
- **Redundancy:** Duplicate or near-duplicate cards detected per batch and later review.

Targets should be set after a small baseline using multiple lessons. “Very high” and “as few as possible” are product intentions, not measurable acceptance thresholds until baseline data exists.

---

## 11. Architecture boundaries

| Concern | Responsibility |
|---|---|
| Shared pipeline skill | Reusable workflow policy and stage rules, independent of a particular language or book |
| Language skill | Target-language grammar, constructions, usage, and review guidance |
| Method/textbook skill | Book-specific layout, exercise conventions, and source-location conventions |
| CLI orchestrator | Stage transitions, user prompts, resumption, and status |
| LLM provider adapter | Optional language/image reasoning and drafting; provider configurable |
| Deterministic services | Inventory, hashing, schemas, counts, deduplication, approvals, file safety |
| Local state/artifacts | Versioned manifests, source references, learner decisions, and outputs |
| Learner and note configuration | Mexican Spanish cue variety, target language, note type, exact field order, and style preferences |
| Future Anki adapter | Authorized import, duplicate handling, verification, import log |

The MVP should use local files and small scripts unless repository experience demonstrates a concrete need for heavier infrastructure. The skill document guides agent behavior; it is not itself a workflow engine.

---

## 12. Incremental implementation roadmap

### Phase 0 — Baseline and contracts

**Depends on:** Existing repository audit.  
**Work:** Define lesson manifest, stage artifacts, versioning, provenance references, approval semantics, and the MVP CLI contract. Define shared-pipeline, per-language, and per-method skill interfaces and precedence. Resolve ambiguity between “target approved,” “draft approved,” and “ready for import.”  
**Acceptance:** Written examples and schemas describe a new lesson end to end; existing lesson artifacts remain preserved and can be treated as regression fixtures. A French + *Vocabulaire Progressif du français – Avancé* skill bundle is specified without lesson-specific workflow code, and active/passive note directions are explicit.

### Phase 1 — Deterministic artifact foundation

**Depends on:** Phase 0.  
**Work:** Implement complete schema validation, cross-artifact consistency checks, safe versioned writes, source hashing/inventory, and approval-state validation.  
**Acceptance:** Invalid enums, missing fields, bad citations, mismatched counts/targets, invalid cloze markup, and attempted overwrite are rejected with actionable errors; current fixtures are evaluated without modifying them.

### Phase 2 — Resumable CLI state machine

**Depends on:** Phase 1.  
**Work:** Add start/status/resume/validate actions and persisted stage state with dependency-aware invalidation.  
**Acceptance:** A simulated interruption resumes from the last valid stage; unchanged work is reused; learner decisions and approved versions are never replaced silently.

### Phase 3 — Source intake and extraction workspace

**Depends on:** Phases 1–2.  
**Work:** Add image inventory/readability checks and structured candidate/evidence capture. Keep user-supplied pages distinct from supplements.  
**Acceptance:** A new multi-image lesson creates stable source IDs, page ordering/quality flags, page-supported candidate citations, and explicit gaps without source invention.

### Phase 4 — Diagnostic and assessment workflow

**Depends on:** Phases 2–3.  
**Work:** Add the quick per-unit active/passive/not-known diagnostic, learner profile use, assessment assembly, and provisional target recommendations.  
**Acceptance:** Ratings/corrections remain verbatim; grouped answers are not improperly expanded; recommendation rationale identifies evidence and uncertainty; no output treats a recommendation as approval.

### Phase 5 — Generic draft generation and review

**Depends on:** Phases 1–4.  
**Work:** Generate drafts from approved targets using note configuration; add editable review and versioned approval.  
**Acceptance:** A lesson not registered in code can produce drafts; each target is approved, each note has one retrieval target, structural checks pass, and learner review is recorded.

### Phase 6 — Quality and efficiency hardening

**Depends on:** Phases 3–5.  
**Work:** Add regression fixtures for additional lessons/languages, human-review rubric, interruption and failure tests, and model-call/cache accounting.  
**Acceptance:** End-to-end acceptance criteria pass on multiple lessons; linguistic and structural outcomes are separately reported; no fixture requires lesson-specific implementation.

### Future phase — AnkiConnect

**Depends on:** Stable approval and draft lifecycle; explicit product authorization.  
**Acceptance:** Only approved drafts import, duplicate checks and partial-failure recovery are tested, note IDs and results are logged, and no import occurs without explicit authorization.

---

## 13. Open product decisions

Resolve these during the relevant implementation phase; avoid expanding the MVP until a decision is needed:

1. Which model providers and image-capable models are acceptable, and what data-transfer consent is required?
2. Should learner profile live in one reusable local file, a per-project config, or both?
3. Which specific target-language skill and textbook/method skill combinations are in the first supported release after French + *Vocabulaire Progressif du français – Avancé*?
4. What precise action constitutes approval of a target set and a draft batch in the CLI?
5. Which export format is required for the first user-approved batch (JSON, TSV, or both)?
6. What level of OCR/page-order automation is reliable enough before asking the learner?
7. Which human linguistic review rubric and baseline thresholds should gate “ready for approval”?

---

## 14. Final definition

The Language Learning to Anki Pipeline is a local-first, resumable CLI workflow that turns supplied textbook lesson images into evidence-linked, learner-personalized, linguistically reviewed Anki note drafts. Deterministic software manages artifacts, validation, state, and approvals; configurable language models assist with interpretation and language generation; the learner answers only necessary questions and explicitly approves targets and drafts.

The learner selects the language and method skills and provides the lesson. The pipeline does the work. The learner quickly confirms what they know and receives useful, single-answer cards with natural Mexican Spanish cues, ready for approval.
