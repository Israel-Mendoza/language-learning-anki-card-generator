#!/usr/bin/env python3
"""Export a validated, approved generic note batch as Anki-importable UTF-8 TSV."""

from __future__ import annotations

import argparse
import csv
import json
import os
import tempfile
from pathlib import Path
from typing import Any

try:
    from scripts.llap import validate_artifact
except ModuleNotFoundError:
    from llap import validate_artifact


def render_tsv(
    draft: dict[str, Any],
    note_config: dict[str, Any],
    note_type_filter: str | None = None,
    anki_note_type_name: str | None = None,
) -> str:
    if draft.get("schema_version") != 2 or draft.get("draft_status") != "approved":
        raise ValueError("only an approved generic schema-v2 draft can be exported")
    mapped = {}
    for item in note_config["note_types"]:
        for name in [item["name"], *item.get("aliases", [])]:
            mapped[name] = item
    notes = [
        note for note in draft["notes"]
        if note_type_filter is None
        or note.get("note_type") == note_type_filter
        or (note.get("note_type") in mapped and mapped[note["note_type"]]["name"] == note_type_filter)
    ]
    if not notes:
        raise ValueError("no approved notes match the selected note type")
    for note in notes:
        if note.get("note_type") not in mapped:
            raise ValueError(f"note type is not configured: {note.get('note_type')}")
    types = list(dict.fromkeys(note["note_type"] for note in notes))
    if anki_note_type_name and (not note_type_filter or len(types) != 1):
        raise ValueError("--anki-note-type-name requires a single --note-type export")
    field_counts = {len(mapped[name]["field_names"]) for name in types}
    if len(field_counts) != 1:
        raise ValueError("mixed Anki import requires configured note types to have the same number of fields")
    field_count = field_counts.pop()
    rows: list[list[str]] = []
    if len(types) == 1:
        type_name = types[0]
        fields = mapped[type_name]["field_names"]
        output_type_name = anki_note_type_name or mapped[type_name]["name"]
        lines = ["#separator:Tab", "#html:false", f"#notetype:{output_type_name}", "#columns:" + "\t".join(fields)]
        for note in notes:
            row_fields = note["fields"]
            rows.append([row_fields.get(field, "") for field in fields])
    else:
        lines = ["#separator:Tab", "#html:false", "#notetype column:1", "#columns:" + "\t".join(["Note Type"] + [f"Field {i}" for i in range(1, field_count + 1)])]
        for note in notes:
            fields = mapped[note["note_type"]]["field_names"]
            rows.append([mapped[note["note_type"]]["name"]] + [note["fields"].get(field, "") for field in fields])
    import io
    buffer = io.StringIO(newline="")
    writer = csv.writer(buffer, delimiter="\t", lineterminator="\n", quoting=csv.QUOTE_MINIMAL)
    writer.writerows(rows)
    return "\n".join(lines) + "\n" + buffer.getvalue()


def write_versioned(directory: Path, text: str, stem: str = "anki-import") -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix=".anki-import-", suffix=".tmp", dir=directory)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as stream:
            stream.write(text)
            stream.flush()
            os.fsync(stream.fileno())
        version = 1
        while True:
            target = directory / f"{stem}.v{version}.tsv"
            try:
                os.link(temporary, target)
                return target
            except FileExistsError:
                version += 1
    finally:
        Path(temporary).unlink(missing_ok=True)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("approved_draft", type=Path)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--note-type", help="export only one configured Anki note type")
    parser.add_argument("--anki-note-type-name", help="use this exact Anki name for a single filtered note-type export")
    args = parser.parse_args()
    try:
        draft = json.loads(args.approved_draft.read_text(encoding="utf-8"))
        problems = validate_artifact("drafts", args.approved_draft)
        if problems:
            raise ValueError("approved draft failed validation: " + "; ".join(problems))
        config_path = (args.approved_draft.parent / draft["note_type_config_file"]).resolve()
        note_config = json.loads(config_path.read_text(encoding="utf-8"))
        content = render_tsv(draft, note_config, args.note_type, args.anki_note_type_name)
        result = write_versioned(args.output_dir, content)
    except (OSError, ValueError, KeyError, TypeError, json.JSONDecodeError) as exc:
        parser.exit(2, f"ERROR: {exc}\n")
    print(f"Wrote {result}; import it manually in Anki after checking the preview. No collection was accessed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
