# Language-learning Anki project

Use `.agents/skills/language-learning-anki/SKILL.md` for the project workflow.

This project performs lesson analysis and structured vocabulary assessment. After explicit user approval of target directions, generate reviewable active-recall and/or passive-recognition note drafts as a separate stage, but never import notes or access an Anki collection. Load the shared pipeline skill together with the selected target-language and textbook/method skill. Do not install packages or modify an Obsidian vault. Preserve supplied note type and field names exactly. Treat prior assistant recommendations as provisional until the user approves them. Keep source evidence, user-reported familiarity, and model estimates distinct; never invent missing metadata or knowledge.

Use progressive disclosure: consult the skill first, then only the relevant reference. Validate JSON reports with `python3 scripts/validate_assessment.py <file>`.
