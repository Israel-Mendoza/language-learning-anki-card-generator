---
name: vocabulaire-progressif-francais-avance
description: Inspect and extract French vocabulary learning units from Vocabulaire Progressif du français – Avancé pages and exercises. Pair with the shared pipeline and French language skill.
publisher: CLE International
---

# Vocabulaire Progressif du français – Avancé

Use this method skill with `language-learning-anki` and `french-language`. It provides source-reading guidance for this textbook; it does not determine learner familiarity, card direction, or approval.

## Inspect the supplied lesson

- Inventory all supplied pages/images first. Read printed page numbers and visible lesson headings to establish order; keep image filename/index separate from the printed page number.
- Inspect lesson/text pages and exercise pages supplied for the lesson. Record missing, repeated, cut-off, blurred, or unreadable pages and ask for clarification only if the gap affects reliable extraction or interpretation.
- Follow the visible organization on the supplied pages (lesson title, thematic section, entry/bullet/dialogue, exercise number/item). Cite the exact location that is actually visible. Do not assume that every lesson has the same page count or layout.
- The repository's Lesson 15 fixture shows thematic sections and bolded expressions on one page and choice, true/false, and sentence-explanation exercises on the next. Treat this as an observed example, not a universal page template.

## Extract conservatively

- Apply the learner-provided CLE International convention: a trailing `*` marks that expression as colloquial. Preserve the marker in source evidence, record register as `informal` with `basis: source_explicit` (not a model estimate), and omit the editorial `*` from the lexical answer. If starred and unstarred alternatives are grouped on one line, keep register per expression or split them before assigning one register; do not apply the marker to the entire group. See the shared `references/cle-international-markers.md`.

- Capture French expressions and constructions printed on the supplied pages, including exact accents, pronominal forms, and complements. Record printed glosses separately from any agent-generated gloss.
- Capture useful sentence patterns only when the page supports them and the unit has independent learning value.
- A bold entry, section heading, vocabulary list, or inline mention proves lesson presence only. It does not by itself prove that an expression was explicitly tested.
- For exercises, cite the exact instruction and item text. Mark a candidate `explicitly_tested` only when the item directly requires that unit and the source provides inspectable evidence; otherwise use lesson context or unknown. Do not supply an inferred answer key as printed evidence.
- If an exercise asks for free production and no answer is printed, cite the prompt as context; do not claim a specific expected expression is the book's answer.
- Keep model-generated examples and suggested vocabulary outside the page-supported candidate inventory.

## Method-specific assessment support

The book can expose several related expressions around a semantic topic. Preserve each distinct unit and construction, then compare semantic and grammatical distinctions during assessment. Do not automatically make every listed expression an active-recall card. Apply the shared one-target-per-card rule and select card directions only after the learner diagnostic and approval.

Use exact page/section/exercise/item citations in assessment entries. The fixture's printed pages 98–99 and its historical Lesson 15 candidates are regression context only; always inspect the currently supplied lesson images before making new claims. Do not apply this skill as if it described *Perfectionnement* or *Communication Progressive*; those editions/series need their own method skills based on supplied pages.
