# Language Learning to Anki Pipeline — Jira-style Backlog

**Source of truth:** [PRD.md](PRD.md), version 1.2  
**Scope:** Work required to turn the current documentation-led project into the reusable pipeline. Existing Lesson 15/16 artifacts are regression fixtures and must not be regenerated or overwritten as part of these stories.

## Delivery order

P0 is the production-critical, no-import MVP path. P1 expands skill coverage after the first French bundle works end to end. AnkiConnect stays P2 and is not required for MVP.

Dependency sketch:

```text
LLAP-01 Skill bundle ─────────────┐
LLAP-02 Data contract ── LLAP-03 Validators ──┐
LLAP-04 State/preservation ────────────────────┤
LLAP-05 Source inventory ─ LLAP-06 Extraction ─┤
                                               ├─ LLAP-08 Assessment/approval
LLAP-07 Learner diagnostic ────────────────────┘             │
                                                             v
                                                LLAP-09 Draft generation
                                                             │
                                                             v
                                                LLAP-10 CLI/review flow
                                                             │
                                                             v
                                                LLAP-11 MVP release gate
```

---

## Epic A — Skill bundle and data foundation

### LLAP-01 — Resolve and load the lesson skill bundle

**Priority:** P0  
**Story:** As a learner, I want to select a target language and textbook/method so the agent loads the shared pipeline and the right specialized guidance for my lesson.

**Acceptance criteria**

- The CLI/agent identifies the shared pipeline skill, one target-language skill, and one or more method skills for a lesson.
- Current French + *Vocabulaire Progressif du français – Avancé* is selectable and its three skills are loaded together.
- Unsupported or ambiguous combinations are reported before analysis; the agent does not silently apply another book’s conventions.
- Shared evidence, approval, preservation, Mexican Spanish, and one-answer rules take precedence over method guidance.
- Adding a book or language skill does not require editing core workflow code.

**Dependencies:** None.  
**Notes:** The skill files now exist, but actual Deep Code discovery/selection has not been verified.

### LLAP-02 — Version the assessment data contract for learner state and card direction

**Priority:** P0  
**Story:** As the pipeline, I need explicit learner familiarity and a separate acquisition direction so “I don’t know” is not confused with “not assessed,” and recognition is not confused with production.

**Acceptance criteria**

- Familiarity supports `active`, `passive`, `not_known`, `unsure`, and `unknown` (unassessed/blank).
- Acquisition direction is a distinct field supporting active recall, passive recognition, exclude, and review/undetermined as appropriate.
- Explicit user responses remain distinguishable from model estimates and recommendations.
- Existing v2 artifacts can be read and validated through a documented compatibility/migration path without rewriting approved artifacts.
- Recommendation counts and reports reconcile after migration; no implicit `unknown` → `not_known` conversion occurs.

**Dependencies:** None.  
**Notes:** Current `assessment.schema.json` has familiarity values but no `not_known`; current recommendation values conflate direction terminology.

### LLAP-03 — Validate generic assessments and note drafts against configuration

**Priority:** P0  
**Story:** As a learner, I want generated artifacts checked against their actual schema and approved targets so an invalid or unauthorized card cannot pass as ready.

**Acceptance criteria**

- JSON Schema validation runs for both assessment and note artifacts, with cross-field checks reported separately.
- The note validator gets field order from note-type configuration and the target/direction allowlist from a user-approved manifest linked to a schema-v3 assessment, rather than a Lesson 15/16 registry.
- It supports configured active and passive note types, including Cloze Bilingual and Clozed Bilingual Reversed, and requires a separate human check for actual template rendering.
- It rejects missing/extra fields, malformed clozes, more than one deletion, unapproved targets, multiple plausible answers encoded as alternatives, duplicate notes, and inconsistent lifecycle/approval state.
- The legacy Lesson 15/16 checks remain as regression coverage, not as the extensibility mechanism.

**Dependencies:** LLAP-02.  
**Notes:** The present note validator only accepts fixed Lesson 15/16 target lists and Cloze Bilingual fields.

### LLAP-04 — Persist lesson state and protect approved artifacts

**Priority:** P0  
**Story:** As a learner, I want interrupted work to resume without losing answers or replacing approved work.

**Acceptance criteria**

- A local manifest records lesson identity, source inventory, stage outputs/versions, pending questions, learner answers, target decisions, drafts, validation results, and approvals.
- Restarting resumes from the last valid stage and reuses unchanged outputs; invalidated stages identify their changed dependencies.
- Writes are atomic or otherwise leave the last valid state recoverable after interruption.
- Approved source-derived outputs and note drafts are not overwritten in place; edits create a new version or require an explicit recorded replacement.
- No Anki collection or Obsidian vault access is needed.

**Dependencies:** LLAP-02.  
**Implementation note:** The versioned manifest schema and atomic state helper now record source fingerprints, answers, stage outputs/dependency hashes, and reusable/invalidation status; artifact publishing uses exclusive versioned filenames. Automatic end-to-end stage orchestration and the full start/resume/review CLI remain in LLAP-10.

---

## Epic B — Sources, diagnostic, and assessment

### LLAP-05 — Inventory lesson images and report source gaps

**Priority:** P0  
**Story:** As a learner, I want to provide a set of lesson images and have the agent establish what pages are present and readable before it makes claims about the lesson.

**Acceptance criteria**

- Multiple common image files can be assigned to a lesson without changing the originals.
- Each source receives a stable ID, content hash, file/media metadata, and recorded inspection status.
- Printed page numbers/order are captured when visible and kept distinct from filenames or upload order.
- Exact duplicates and likely missing, repeated, out-of-order, blurred, or cut-off pages are flagged when detectable.
- The system records gaps and asks only when they block reliable processing; it never reconstructs missing source text.

**Dependencies:** LLAP-04.  
**Out of scope:** Broad PDF/document support until image intake is reliable.
**Implementation note:** Deterministic image inventory fingerprints supported image files, records metadata, preserves distinct duplicate files, reports filename sequence hints, and writes versioned validated inventory artifacts. A visual inspection record captures printed page numbers and readability separately, reports out-of-order pages, and creates blocking pending questions only for possible filename gaps or unreadable/uncertain pages. Validated with a fresh two-page lesson sample; source order/page details were captured without extracting lesson content.

### LLAP-06 — Capture page-supported candidates with resolvable evidence

**Priority:** P0  
**Story:** As a learner, I want each textbook-derived candidate to point back to the exact page and exercise evidence that supports it.

**Acceptance criteria**

- Candidates are stored as learning units with exact attested forms and visible constructions.
- Each page-supported unit links to source ID and page/section/exercise/item location, with concise observed evidence.
- Source presence, lesson context, explicit exercise testing, not-seen, and unknown remain distinct.
- `explicitly_tested` requires inspectable evidence; bold/listed material or inferred answers do not qualify by themselves.
- Model-generated candidates, glosses, and contexts are labeled separately and never represented as textbook evidence.

**Dependencies:** LLAP-03, LLAP-05.
**Implementation note:** Added a dedicated extraction schema and validator that checks citation membership/page agreement against the inspected inventory, distinguishes page presence from exercise evidence, requires inspected exercise citations for `explicitly_tested`, and stores model suggestions separately. It does not transcribe pages; an agent or vision stage supplies observed text and location, which still need source review.

### LLAP-07 — Provide a quick, resumable per-unit learner diagnostic

**Priority:** P0  
**Story:** As a learner, I want to quickly mark vocabulary I can use, recognize, or do not know so target selection reflects my actual knowledge.

**Acceptance criteria**

- Every queried unit has quick choices: active, passive, not known, unsure, and unanswered/unknown.
- Only familiarity not reliably established by explicit saved answers is asked; unresolved items are shown in short batches rather than silently omitted.
- One response is recorded per unit; a group answer is not expanded to every member without confirmation.
- Corrections and comments are optional; cognate assistance is a separate optional qualifier when relevant.
- Answers persist verbatim and resume without repeating completed items.
- Exercise performance, nationality, native language, or model confidence never creates a learner familiarity answer.

**Dependencies:** LLAP-02, LLAP-04, LLAP-06.
**Implementation note:** Added deterministic short-batch preparation, saved-answer skipping, one-unit response validation, optional correction/comment/cognate qualifier storage, and answer history that preserves corrected responses. The persisted question queue is per unit; the full conversational/CLI interaction remains LLAP-10.

### LLAP-08 — Assemble auditable assessment and target-direction decisions

**Priority:** P0  
**Story:** As a learner, I want a concise recommendation for active recall, passive recognition, exclusion, or further review that explains evidence and uncertainty.

**Acceptance criteria**

- Source evidence, familiarity, frequency, register, learner utility, production gap, recommendation, and card direction are represented separately.
- Every estimate has a basis and rationale; model estimates are labeled.
- Exercise evidence cannot be the only basis for active/passive promotion.
- Near-synonyms and constructions are distinguished; at most one initial active-recall target is selected from a contrast group unless distinct contexts and independent value justify separate cards.
- JSON and Markdown companions reconcile entries, counts, and classifications.
- Recommendations remain provisional until explicit learner approval of target(s) and direction(s).

**Dependencies:** LLAP-02, LLAP-03, LLAP-06, LLAP-07.
**Implementation note:** Assessment validation now rejects blanket approval and non-provisional recommendations, checks near-synonym active targets for distinct contexts, and deterministic Markdown output is rendered from validated JSON with matching counts. Per-target approvals remain separate in the existing approved-target manifest contract. Linguistic truth and the quality of the rationale still require review.

---

## Epic C — Drafting, review, and MVP operation

### LLAP-09 — Draft active-recall and passive-recognition cards

**Priority:** P0  
**Story:** As a learner, I want approved targets turned into useful cards in my configured note types, with Mexican Spanish cues.

**Acceptance criteria**

- Drafts are generated only for explicitly approved target/direction pairs.
- Active recall uses a Mexican Spanish cue and target-language context to retrieve one target-language form.
- Passive recognition uses a verified reverse cloze or equivalent note direction and does not require unaided production.
- Every card has one intended answer. If multiple answers could fit, separate cards use different, disambiguating examples and contexts.
- Spanish is natural Mexican Spanish; relevant colloquial/vulgar language is retained without euphemism, while gratuitous vulgarity is avoided.
- French construction, register, semantics, and Spanish cue alignment receive a separate linguistic review; unavailable media/pronunciation remains empty.
- Draft generation creates new versioned artifacts and leaves assessments and approved artifacts unchanged.

**Dependencies:** LLAP-03, LLAP-08.
**Implementation note:** Added an approved-target-only assembly path that fills configured note fields, records one intended answer per card, rejects missing/unapproved pairs and writes a new versioned draft only after generic validation. It is deterministic and makes no LLM/API call. Content quality remains the selected language skill plus a separate human linguistic review; the draft remains awaiting user review and no Anki import occurs.

### LLAP-10 — Orchestrate the workflow and review in Deep Code CLI

**Priority:** P0  
**Story:** As a learner, I want to start/resume a lesson, answer only needed questions, and approve cards without manually coordinating tools or switching conversational products.

**Acceptance criteria**

- CLI actions support start, status, resume, validate, and review/approval.
- The interface shows current status, missing input, pending learner decisions, validation findings, and the next useful action.
- Approval distinguishes target-direction approval from draft review approval.
- Learner can approve/reject/request edits per card and approve a batch; decisions are recorded against artifact versions.
- External model transfer is disclosed and follows configured provider policy.
- MVP never connects to Anki or imports notes.

**Dependencies:** LLAP-01, LLAP-04, LLAP-07, LLAP-08, LLAP-09.
**Implementation note:** A unified local CLI now exposes session start/status/resume, image inventory, deterministic artifact validation, diagnostic batches/answers, explicit target approval manifests, per-card review decisions, and new-version batch approval. `resume` reports the next stage; model-dependent extraction/drafting still need an agent turn. No Anki import command exists. Provider disclosure/routing and end-to-end agent orchestration remain release-gate work.

### LLAP-11 — Meet the MVP release gate on a new lesson

**Priority:** P0  
**Story:** As the product owner, I want evidence that the reusable workflow works beyond the existing lesson artifacts before calling it production-ready.

**Acceptance criteria**

- A new lesson completes source intake through learner-approved active/passive drafts without lesson-specific code changes.
- A forced interruption/resume test preserves answers and avoids repeating unchanged work.
- Existing Lesson 15/16 regression tests and validators still pass; approved artifacts remain unchanged.
- Structural validation and linguistic review are reported separately.
- Acceptance records at least one complete run and known limitations; no paid-provider call occurs during automated tests.

**Dependencies:** LLAP-01 through LLAP-10.  
**Note:** Use a newly supplied/authorized lesson for end-to-end evaluation; do not reprocess Lessons 15/16 as part of this story.
**Implementation note:** A no-provider end-to-end integration test now simulates source inventory, extraction, interruption/resume, diagnostic answers, assessment, approval, active/passive draft assembly, card review, and final batch approval using synthetic data. It proves deterministic plumbing only; a real lesson still needs visual/linguistic review and explicit learner decisions before the MVP release gate can pass.

---

## Epic D — Expand skill coverage

### LLAP-12 — Add French method skills for Perfectionnement and Communication Progressive

**Priority:** P1  
**Story:** As a French learner, I want the correct page and exercise guidance for each book/level so the shared workflow can process new methods without confusing their conventions.

**Acceptance criteria**

- Create distinct method skills for *Vocabulaire Progressif du français – Perfectionnement*, *Communication Progressive du français – Avancé*, and *Communication Progressive du français – Perfectionnement* based on supplied pages.
- Each skill records verified lesson/page/exercise conventions and known limits; no uninspected convention is stated as fact.
- All three use the shared pipeline and French language skill without custom orchestration code.
- Tests confirm routing and source-citation behavior for each bundle.

**Dependencies:** LLAP-01, LLAP-05, LLAP-06.

### LLAP-13 — Add German language and Assimil method skills

**Priority:** P1  
**Story:** As a learner studying German with *Assimil El alemán*, I want German-specific review and the correct method guidance while retaining the same pipeline and Mexican Spanish cues.

**Acceptance criteria**

- Add a German language skill and a distinct *Assimil El alemán* method skill based on supplied lesson material.
- German gender, inflection, verb forms, and usage checks are language-skill responsibilities; Assimil page/lesson conventions are method-skill responsibilities.
- Spanish cues remain Mexican Spanish and use configured note fields.
- The same core pipeline processes a German lesson without lesson-specific code changes.

**Dependencies:** LLAP-01, LLAP-05, LLAP-06, LLAP-09.

---

## Epic E — Future integration

### LLAP-14 — Import approved notes through AnkiConnect

**Priority:** P2  
**Story:** As a learner, I want explicitly approved cards imported safely and verified in Anki when I authorize it.

**Acceptance criteria**

- Import requires explicit authorization immediately before the operation.
- Only approved drafts are eligible.
- Duplicate checks, idempotent/recoverable partial imports, returned note IDs, and import history are supported.
- Import outcome is verified and failures are reported without silently duplicating notes.
- No collection access/import is part of the MVP release gate.

**Dependencies:** LLAP-11 and a separate integration authorization/design review.

---

## Production readiness definition

The first production release is the P0 set (LLAP-01–11): one working French/Avancé bundle, a data model that preserves the learner's answers, auditable image-to-assessment flow, approved active/passive drafts, CLI review, and resume-safe artifacts. The later book/language skills (P1) extend coverage; AnkiConnect (P2) remains separate.
