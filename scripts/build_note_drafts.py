#!/usr/bin/env python3
"""Assemble versioned generic note drafts from approved targets and authored content."""

from __future__ import annotations

import argparse
import json
import os
import tempfile
from pathlib import Path
from typing import Any

try:
    from scripts.jsonschema_validation import validate_instance
    from scripts.validate_anki_notes import errors as note_errors
except ModuleNotFoundError:
    from jsonschema_validation import validate_instance
    from validate_anki_notes import errors as note_errors


ROOT = Path(__file__).resolve().parents[1]


def assemble(authored: dict[str, Any], approvals: dict[str, Any], note_config: dict[str, Any],
             approvals_path: Path, config_path: Path, output_dir: Path, assessment: dict[str, Any]) -> dict[str, Any]:
    errors = validate_instance(authored, ROOT / "schemas" / "note-authoring.schema.json")
    if errors:
        raise ValueError("authored content schema errors: " + "; ".join(errors))
    approval_schema_errors = validate_instance(approvals, ROOT / "schemas" / "approved-targets.schema.json")
    if approval_schema_errors:
        raise ValueError("approved-target manifest schema errors: " + "; ".join(approval_schema_errors))
    config_schema_errors = validate_instance(note_config, ROOT / "schemas" / "note-type-config.schema.json")
    if config_schema_errors:
        raise ValueError("note-type configuration schema errors: " + "; ".join(config_schema_errors))
    if authored.get("lesson_id") != approvals.get("lesson_id"):
        raise ValueError("authored lesson_id must match approved-target manifest")
    types = {item["name"]: item for item in note_config.get("note_types", []) if isinstance(item, dict) and isinstance(item.get("name"), str)}
    type_by_direction = {}
    for item in types.values():
        type_by_direction.setdefault(item.get("direction"), []).append(item)
    requested = {}
    for card in authored["cards"]:
        pair = (card["target"], card["direction"])
        if pair in requested:
            raise ValueError(f"duplicate authored target/direction pair: {pair}")
        requested[pair] = card
    approved = [(item["target"], item["direction"]) for item in approvals.get("targets", [])]
    if set(requested) != set(approved) or len(requested) != len(approved):
        missing = [pair for pair in approved if pair not in requested]
        extra = [pair for pair in requested if pair not in approved]
        raise ValueError(f"authored cards must exactly match approved target/direction pairs; missing={missing}, unapproved={extra}")
    notes = []
    for target, direction in approved:
        card = requested[(target, direction)]
        note_type_name = card.get("note_type")
        if note_type_name is None:
            options = type_by_direction.get(direction, [])
            if len(options) != 1:
                raise ValueError(f"select exactly one configured note type for {direction}; found {len(options)}")
            note_type_name = options[0]["name"]
        config = types.get(note_type_name)
        if config is None or config.get("direction") != direction:
            raise ValueError(f"note type {note_type_name!r} is not configured for {direction}")
        authored_fields = card["fields"]
        extra_fields = set(authored_fields) - set(config["field_names"])
        if extra_fields:
            raise ValueError(f"unconfigured fields for {target}: {sorted(extra_fields)}")
        fields = {name: authored_fields.get(name, "") for name in config["field_names"]}
        notes.append({"target": target, "direction": direction, "note_type": note_type_name,
                      "intended_answer": card["intended_answer"], "fields": fields})
    try:
        approvals_ref = os.path.relpath(approvals_path.resolve(), output_dir.resolve())
        config_ref = os.path.relpath(config_path.resolve(), output_dir.resolve())
    except ValueError as exc:
        raise ValueError("artifact references must be expressible as relative paths from the output directory") from exc
    result = {"schema_version": 2, "lesson_id": authored["lesson_id"], "approved_targets_file": approvals_ref,
              "note_type_config_file": config_ref, "draft_status": "awaiting_user_review", "notes": notes}
    problems = note_errors(result, approvals, note_config, assessment)
    if problems:
        raise ValueError("assembled draft did not pass note validation: " + "; ".join(problems))
    return result


def write_versioned(output_dir: Path, draft: dict[str, Any], stem: str = "anki-note-drafts") -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    payload = (json.dumps(draft, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    fd, temp_name = tempfile.mkstemp(prefix=".draft-", suffix=".tmp", dir=output_dir)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        version = 1
        while True:
            path = output_dir / f"{stem}.v{version}.json"
            try:
                os.link(temp_name, path)
                return path
            except FileExistsError:
                version += 1
    finally:
        Path(temp_name).unlink(missing_ok=True)


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("authored", type=Path, help="language-reviewed note content JSON")
    parser.add_argument("approvals", type=Path, help="explicitly user-approved target manifest")
    parser.add_argument("--note-types", type=Path, default=ROOT / "schemas" / "note-types.json")
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    try:
        authored, approvals, note_config = read_json(args.authored), read_json(args.approvals), read_json(args.note_types)
        assessment_path = Path(approvals["assessment_file"])
        if not assessment_path.is_absolute():
            assessment_path = args.approvals.resolve().parent / assessment_path
        assessment = read_json(assessment_path)
        draft = assemble(authored, approvals, note_config, args.approvals, args.note_types, args.output_dir, assessment)
        path = write_versioned(args.output_dir, draft)
    except (OSError, ValueError, KeyError, TypeError, json.JSONDecodeError) as exc:
        parser.exit(2, f"ERROR: {exc}\n")
    print(f"Wrote review draft {path}; nothing was imported into Anki.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
