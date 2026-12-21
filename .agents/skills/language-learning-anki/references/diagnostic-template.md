# Learner familiarity diagnostic

Use after inspecting the supplied pages, extracting page-supported candidates, and checking exercise evidence. Ask only about learning units whose familiarity is not reliably established by the learner's explicit saved answers or current reply. Keep the interaction quick: one answer per unit, compact choices, and optional corrections.

## Choices

For each unit, the learner selects one:

- `active` — I can produce/use this expression in the target language.
- `passive` — I recognize and understand it, but would not confidently produce it.
- `not_known` — I do not know it.
- `unsure` — I may know it, but I am not sure.
- blank / `unknown` — I have not assessed this or prefer not to answer.

`not_known` is a learner-confirmed state; `unknown` is unassessed. Never merge them. Familiarity is separate from the later recommendation to study a unit through active recall, passive recognition, exclude it, or review it.

## Compact per-unit format

Present the learning unit, exact construction if relevant, concise sense, and its exact source location on every row (source ID, printed page, and section/exercise/item when visible). Do not rely on a general source summary to stand in for item-level citations. Make it easy to answer as numbered choices or a toggle-style interface. Do not require comments or cognate explanations for every item.

| ID | Family | Learning unit / frame | Location | Short sense | Rating | Optional correction or note |
|---|---|---|---|---|---|---|
| 1 | planning | `envisager de + infinitif` | p. 98, visible section/item | consider doing | active / passive / not_known / unsure / unknown | |
| 2 | decisions | … | … | … | … | |

Keep related items grouped visually, but ask for a separate rating for every unit whose status is uncertain. Do not infer a rating for all group members from one group answer. If the list is long, split the unresolved units into short batches and offer a secondary batch; do not silently drop candidates whose familiarity is unresolved.

## Recognition qualifier (only when useful)

If cognate assistance would alter the assessment, ask whether recognition is partly Spanish-cognate-assisted (`yes` / `no` / `unsure`). Store it as a separate learner-reported qualifier. Never infer it from the learner's native language or the expression's appearance.

## Capture rules

- Preserve each choice, correction, and comment as reported.
- Do not ask again for confirmed saved familiarity unless the learner asks to revise it or the current context makes it unreliable.
- Do not infer familiarity from exercise performance.
- Only page-supported units belong in the primary diagnostic. Keep any model-suggested extras separately labeled and optional.
- New assessment JSON uses schema v3, which supports `not_known` separately from `unknown`. Existing schema-v2 artifacts do not support it and must not be rewritten or have `not_known` collapsed into `unknown`.

## Workflow helper

`scripts/diagnostic.py` builds the next short batch from extraction candidates and saved learner answers. It persists one pending question per unanswered unit, includes the exact source location on each row, and skips every unit with an explicit saved response. `record_diagnostic_answer` accepts one unit ID and one familiarity value; optional correction/comment and the separate `cognate_assisted` flag are saved with it. Corrections append to `answer_history` while `learner_answers` retains the latest response for resume. Choosing `unknown` or `unsure` counts as a response and is not repeatedly asked in the same workflow.
