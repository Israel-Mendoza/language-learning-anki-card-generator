# Existing Anki note types

Names and fields below are recorded exactly as supplied. This is documentation only; do not modify the collection or note types.

| Note type | Fields, in supplied order |
|---|---|
| Basic language | Front; Back; Pronunciation; Image; Register |
| Basic Reversed | Target Language; Translation; Comments; Synonyms; Antonyms; Image; Audio |
| Cloze Bilingual | Spanish Sentence; Clozed Sentence; Pronunciation; Image; Notes; Audio |
| Cloze Bilingual Reversed | Original Sentence; Clozed Sentence - Spanish; Pronunciation; Image; Notes; Audio |
| Clozed Monolingual | Text; Image; Type of question; Back Extra |
| German Noun | Español; Gender; Deutsch; Plural; Image; Pronunciation; Example Spanish; Example German; Notes; Hint |
| German Verb | Front; German Infinitive; German 3rd Person Present; Auxiliary; Past Participle; Image; Example in Spanish; Example in German; Notes |

## Selection preferences

- **Cloze Bilingual**: primary contextual acquisition type.
- **Basic language**: selective standalone vocabulary.
- **Basic Reversed** and **Cloze Bilingual Reversed**: passive recognition.
- **Clozed Monolingual**: context-supported target-language recall.
- **German Noun** and **German Verb**: German morphology and examples.

These names and fields remain the user-supplied configuration. `schemas/note-types.json` configures Cloze Bilingual for active recall and Cloze Bilingual Reversed for passive recognition. `Clozed Bilingual Reversed` remains a compatibility alias for the approved Lesson 14 artifact created before the exact Anki name was confirmed. New drafts and exports use the canonical name. Generic schema-v2 drafts are checked against this config and a user-approved target manifest. Structural validation does not verify how an Anki template renders the fields. No note is imported.

## Supplied Basic language template reference

The user supplied a front template that conditionally displays `Register`, then `Front`, then `Image`; the back shows the front side, an answer divider, `Back`, and conditional `Pronunciation`. The supplied CSS styles the card, term, register labels (`formal`, `informal`, `vulgar`) and pronunciation, including night mode. Preserve the original template in the conversation as the source of truth; this summary is for reference and does not authorize changes. No templates were supplied here for the other note types.
