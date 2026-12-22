#!/usr/bin/env python3
"""Validate legacy Lesson 15/16 drafts and generic schema-v2 note drafts.

Generic drafts are checked against a user-approved target manifest and a
note-type configuration. Linguistic naturalness and semantic correctness
remain human review responsibilities.
"""
import argparse
import json
import re
import sys
from pathlib import Path

try:
    from scripts.jsonschema_validation import validate_instance
except ModuleNotFoundError:
    from jsonschema_validation import validate_instance

LEGACY_FIELDS = ["Spanish Sentence", "Clozed Sentence", "Pronunciation", "Image", "Notes", "Audio"]
LEGACY_CLOZE = re.compile(r"\{\{c1::(.+?)\}\}")
ANY_CLOZE = re.compile(r"\{\{c(\d+)::(.*?)\}\}")
DIRECTIONS = {"active_recall", "passive_recognition"}
ALTERNATIVE_MARKER = re.compile(r"(?i)(?:\s/\s|\s+(?:ou|or)\s+|\s\|\s)")
LESSONS = {
    "lesson-15": {
        "assessment_file": "output/lesson-15-assessment-v2.json",
        "targets": ["trancher", "tenter le coup", "sur un coup de tête", "à contrecœur", "tirer au sort / tirage au sort", "se présenter à"],
        "expected": {"trancher": "tranch", "tenter le coup": "tenter le coup", "sur un coup de tête": "sur un coup de tête", "à contrecœur": "à contrecœur", "tirer au sort / tirage au sort": "tiré au sort", "se présenter à": "se présentera au"},
    },
    "lesson-16": {
        "assessment_file": "output/lesson-16-assessment-v2.json",
        "targets": ["prendre contact avec", "convaincre quelqu'un de + infinitif", "inciter quelqu'un à + infinitif", "tenir parole", "conseiller"],
        "expected": {"prendre contact avec": "pris contact avec", "convaincre quelqu'un de + infinitif": "convaincu", "inciter quelqu'un à + infinitif": "incité", "tenir parole": "tenu parole", "conseiller": "conseille"},
    },
}
COUNT_WORDS = {0: "zero", 1: "one", 2: "two", 3: "three", 4: "four", 5: "five", 6: "six", 7: "seven"}
ROOT = Path(__file__).resolve().parents[1]
SCHEMAS = ROOT / "schemas"


def _approval_errors(data, approvals, assessment):
    out = validate_instance(approvals, SCHEMAS / "approved-targets.schema.json")
    if not isinstance(approvals, dict):
        return ["generic drafts require an approved-target manifest object"]
    allowed_manifest_keys = {"schema_version", "lesson_id", "assessment_file", "approval_status", "approved_by", "approved_at", "targets"}
    if set(approvals) - allowed_manifest_keys: out.append("approved-target manifest contains unknown fields")
    if approvals.get("schema_version") != 1:
        out.append("approved-target manifest schema_version must be 1")
    if approvals.get("approval_status") != "user_approved":
        out.append("approved-target manifest approval_status must be user_approved")
    if approvals.get("lesson_id") != data.get("lesson_id"):
        out.append("approved-target manifest lesson_id does not match drafts")
    if not isinstance(assessment, dict):
        out.append("generic drafts require their referenced assessment object")
    elif assessment.get("schema_version") != 3 or assessment.get("lesson_id") != data.get("lesson_id"):
        out.append("referenced assessment must be schema v3 and match the lesson")
    assessment_entries = {e.get("expression"): e for e in assessment.get("entries", []) if isinstance(e, dict) and isinstance(e.get("expression"), str)} if isinstance(assessment, dict) and isinstance(assessment.get("entries"), list) else {}
    for key in ("assessment_file", "approved_by", "approved_at"):
        if not isinstance(approvals.get(key), str) or not approvals[key].strip():
            out.append(f"approved-target manifest {key} must be a non-empty string")
    targets = approvals.get("targets")
    if not isinstance(targets, list) or not targets:
        out.append("approved-target manifest targets must be a non-empty array")
        return out, []
    pairs = []
    seen = set()
    for i, item in enumerate(targets):
        if not isinstance(item, dict):
            out.append(f"approved-target manifest targets[{i}] must be an object")
            continue
        if set(item) != {"target", "direction"}: out.append(f"approved-target manifest targets[{i}] must contain only target and direction")
        target, direction = item.get("target"), item.get("direction")
        if not isinstance(target, str) or not target.strip():
            out.append(f"approved-target manifest targets[{i}].target must be non-empty")
            continue
        if ALTERNATIVE_MARKER.search(target): out.append(f"approved target {target!r} appears to contain multiple answer options")
        if not isinstance(direction, str) or direction not in DIRECTIONS:
            out.append(f"approved-target manifest targets[{i}].direction invalid")
            continue
        pair = (target, direction)
        if pair in seen:
            out.append(f"duplicate approved target/direction: {target} ({direction})")
        seen.add(pair)
        pairs.append(pair)
        entry = assessment_entries.get(target)
        expected_recommendation = "active" if direction == "active_recall" else "passive"
        if entry is None:
            out.append(f"approved target {target!r} is not present in the referenced assessment")
        elif entry.get("acquisition_direction") != direction or entry.get("recommendation") != expected_recommendation:
            out.append(f"approved target {target!r} direction does not match its assessment recommendation")
    return out, pairs


def _note_type_map(note_types):
    out = validate_instance(note_types, SCHEMAS / "note-type-config.schema.json")
    if not isinstance(note_types, dict) or note_types.get("schema_version") != 1:
        return ["note-type configuration schema_version must be 1"], {}
    if set(note_types) != {"schema_version", "note_types"}: out.append("note-type configuration must contain only schema_version and note_types")
    records = note_types.get("note_types")
    if not isinstance(records, list) or not records:
        return ["note-type configuration note_types must be a non-empty array"], {}
    mapped = {}
    for i, item in enumerate(records):
        if not isinstance(item, dict):
            out.append(f"note_types[{i}] must be an object")
            continue
        if set(item) - {"name", "aliases", "direction", "field_names", "required_nonempty_fields", "cloze_field"} or {"name", "direction", "field_names", "required_nonempty_fields", "cloze_field"} - set(item): out.append(f"note_types[{i}] has missing or unknown fields")
        name, direction = item.get("name"), item.get("direction")
        aliases = item.get("aliases", [])
        fields, required, cloze_field = item.get("field_names"), item.get("required_nonempty_fields"), item.get("cloze_field")
        if not isinstance(name, str) or not name.strip():
            out.append(f"note_types[{i}].name must be non-empty")
            continue
        if name in mapped:
            out.append(f"duplicate note type configuration: {name}")
            continue
        if not isinstance(direction, str) or direction not in DIRECTIONS:
            out.append(f"note_types[{i}].direction invalid")
        if not isinstance(fields, list) or not fields or any(not isinstance(x, str) or not x for x in fields) or len(fields) != len(set(fields)):
            out.append(f"note_types[{i}].field_names must be a non-empty unique string array")
            fields = []
        if not isinstance(required, list) or any(not isinstance(x, str) for x in required) or len(required) != len(set(required)) or any(x not in fields for x in required):
            out.append(f"note_types[{i}].required_nonempty_fields must name configured fields")
            required = []
        if cloze_field not in fields:
            out.append(f"note_types[{i}].cloze_field must name a configured field")
        config = {"name": name, "direction": direction, "field_names": fields, "required_nonempty_fields": required, "cloze_field": cloze_field}
        if not isinstance(aliases, list) or any(not isinstance(alias, str) or not alias.strip() for alias in aliases):
            out.append(f"note_types[{i}].aliases must be an array of non-empty strings")
            aliases = []
        for alias in aliases:
            if alias in mapped or alias == name:
                out.append(f"duplicate note type configuration alias: {alias}")
            else:
                mapped[alias] = config
        mapped[name] = config
    return out, mapped


def _lifecycle_errors(data, note_count):
    out = []
    status = data.get("draft_status")
    if not isinstance(status, str) or status not in {"awaiting_user_review", "approved"}:
        out.append("draft_status must be awaiting_user_review or approved")
    record = data.get("approval_record")
    if status == "approved":
        if not isinstance(record, dict):
            out.append("approved drafts require an approval_record object")
        else:
            if set(record) != {"review_type", "result", "notes_reviewed", "approved_by", "date", "statement"}: out.append("approval_record has missing or unknown fields")
            if record.get("review_type") != "human_linguistic_review": out.append("approval_record.review_type must be human_linguistic_review")
            if record.get("result") != "passed": out.append("approval_record.result must be passed")
            if not isinstance(record.get("notes_reviewed"), int) or record["notes_reviewed"] != note_count: out.append("approval_record.notes_reviewed must equal the number of notes")
            for key in ("approved_by", "date", "statement"):
                if not isinstance(record.get(key), str) or not record[key].strip(): out.append(f"approval_record.{key} must be non-empty")
    elif record is not None:
        out.append("approval_record is only valid when draft_status is approved")
    return out


def _legacy_errors(data):
    out = validate_instance(data, SCHEMAS / "anki-notes.schema.json")
    for key, expected in (("schema_version", 1), ("note_type", "Cloze Bilingual"), ("field_names", LEGACY_FIELDS), ("active_acquisition_approval", "user_approved")):
        if data.get(key) != expected: out.append(f"{key} must equal {expected!r}")
    lesson = LESSONS.get(data.get("lesson_id"))
    if lesson is None: out.append(f"lesson_id must be one of {sorted(LESSONS)}")
    if not lesson or data.get("assessment_file") != lesson["assessment_file"]: out.append("assessment_file does not match the legacy lesson registry")
    out.extend(_lifecycle_errors(data, len(data.get("notes", [])) if isinstance(data.get("notes"), list) else 0))
    targets = lesson.get("targets", []) if lesson else []
    expected = lesson.get("expected", {}) if lesson else {}
    notes = data.get("notes")
    if not isinstance(notes, list): return out + ["notes must be an array"]
    if [n.get("target") for n in notes if isinstance(n, dict)] != targets:
        out.append("notes must contain each legacy approved target once and in canonical order")
    if targets and len(notes) != len(targets):
        out.append(f"exactly {COUNT_WORDS.get(len(targets), len(targets))} notes are required")
    for i, note in enumerate(notes):
        if not isinstance(note, dict): out.append(f"notes[{i}] must be an object"); continue
        if list(note) != ["target", "fields"]: out.append(f"notes[{i}] keys must be target, fields in order")
        fields = note.get("fields")
        if not isinstance(fields, dict): out.append(f"notes[{i}].fields must be an object"); continue
        if list(fields) != LEGACY_FIELDS: out.append(f"notes[{i}].fields must use exact field names and order")
        for key in LEGACY_FIELDS:
            if not isinstance(fields.get(key), str): out.append(f"notes[{i}].{key} must be a string")
        text = fields.get("Clozed Sentence", "")
        matches = LEGACY_CLOZE.findall(text) if isinstance(text, str) else []
        if len(matches) != 1: out.append(f"notes[{i}] must contain exactly one c1 cloze deletion")
        elif not matches[0].strip(): out.append(f"notes[{i}] cloze deletion must not be empty")
        elif i < len(targets) and expected.get(targets[i], "") not in matches[0]: out.append(f"notes[{i}] cloze deletion does not test its approved target")
        for key in ("Spanish Sentence", "Notes"):
            if isinstance(fields.get(key), str) and not fields[key].strip(): out.append(f"notes[{i}].{key} must not be empty")
    return out


def _generic_errors(data, approvals, note_types, assessment):
    out = validate_instance(data, SCHEMAS / "anki-notes-v2.schema.json")
    allowed_keys = {"schema_version", "lesson_id", "approved_targets_file", "note_type_config_file", "draft_status", "approval_record", "notes"}
    required_keys = allowed_keys - {"approval_record"}
    if set(data) - allowed_keys: out.append("generic draft contains unknown top-level fields")
    if required_keys - set(data): out.append("generic draft is missing required top-level fields")
    if data.get("schema_version") != 2: out.append("generic note drafts schema_version must be 2")
    if not isinstance(data.get("lesson_id"), str) or not data["lesson_id"].strip(): out.append("lesson_id must be non-empty")
    for key in ("approved_targets_file", "note_type_config_file"):
        if not isinstance(data.get(key), str) or not data[key].strip(): out.append(f"{key} must be a non-empty string")
    approval_errors, approved_pairs = _approval_errors(data, approvals, assessment)
    out.extend(approval_errors)
    type_errors, type_map = _note_type_map(note_types)
    out.extend(type_errors)
    notes = data.get("notes")
    if not isinstance(notes, list) or not notes:
        out.append("notes must be a non-empty array")
        return out + _lifecycle_errors(data, 0)
    pairs = []
    seen = set()
    for i, note in enumerate(notes):
        if not isinstance(note, dict): out.append(f"notes[{i}] must be an object"); continue
        expected_note_keys = ["target", "direction", "note_type"] + (["intended_answer"] if "intended_answer" in note else []) + ["fields"]
        if list(note) != expected_note_keys:
            out.append(f"notes[{i}] keys must be target, direction, note_type, fields in order")
        target, direction, name, fields = note.get("target"), note.get("direction"), note.get("note_type"), note.get("fields")
        if not isinstance(target, str) or not target.strip(): out.append(f"notes[{i}].target must be non-empty"); continue
        if not isinstance(direction, str) or direction not in DIRECTIONS:
            out.append(f"notes[{i}].direction invalid")
            continue
        pair = (target, direction)
        pairs.append(pair)
        if pair in seen: out.append(f"duplicate note target/direction: {target} ({direction})")
        seen.add(pair)
        if not isinstance(name, str): out.append(f"notes[{i}].note_type must be a string"); continue
        config = type_map.get(name)
        if not config:
            out.append(f"notes[{i}].note_type is not configured: {name!r}")
            continue
        if config["direction"] != direction:
            out.append(f"notes[{i}].direction does not match configured note type {name!r}")
        if not isinstance(fields, dict): out.append(f"notes[{i}].fields must be an object"); continue
        if list(fields) != config["field_names"]:
            out.append(f"notes[{i}].fields must match configured names and order for {name!r}")
        for key, value in fields.items():
            if not isinstance(value, str): out.append(f"notes[{i}].fields[{key!r}] must be a string")
        for key in config["required_nonempty_fields"]:
            if not isinstance(fields.get(key), str) or not fields[key].strip(): out.append(f"notes[{i}].fields[{key!r}] must be non-empty")
        cloze_field = config["cloze_field"]
        for key, value in fields.items():
            if key != cloze_field and isinstance(value, str) and "{{c" in value:
                out.append(f"notes[{i}] cloze deletion must appear only in configured field {cloze_field!r}")
        text = fields.get(cloze_field, "") if isinstance(cloze_field, str) else ""
        matches = ANY_CLOZE.findall(text) if isinstance(text, str) else []
        if len(matches) != 1:
            out.append(f"notes[{i}] must contain exactly one cloze deletion in {cloze_field!r}")
        elif matches[0][0] != "1":
            out.append(f"notes[{i}] cloze deletion must use c1")
        elif not matches[0][1].strip():
            out.append(f"notes[{i}] cloze deletion must not be empty")
        elif ALTERNATIVE_MARKER.search(matches[0][1]):
            out.append(f"notes[{i}] cloze target appears to contain multiple answer options")
        if isinstance(note.get("intended_answer"), str) and len(matches) == 1:
            answer = " ".join(re.findall(r"[^\W_]+", note["intended_answer"].casefold(), flags=re.UNICODE))
            clozed = " ".join(re.findall(r"[^\W_]+", matches[0][1].casefold(), flags=re.UNICODE))
            if not answer or answer not in clozed:
                out.append(f"notes[{i}] cloze deletion does not contain its intended_answer")
        if isinstance(text, str):
            without_valid = ANY_CLOZE.sub("", text)
            if "{{c" in without_valid or "}}" in without_valid: out.append(f"notes[{i}] contains malformed cloze syntax")
    if approved_pairs and pairs != approved_pairs:
        out.append("notes must contain each approved target/direction exactly once and in manifest order")
    out.extend(_lifecycle_errors(data, len(notes)))
    return out


def errors(data, approvals=None, note_types=None, assessment=None):
    if not isinstance(data, dict): return ["top level must be an object"]
    version = data.get("schema_version")
    if version == 1: return _legacy_errors(data)
    if version == 2: return _generic_errors(data, approvals, note_types, assessment)
    return ["schema_version must be 1 (legacy) or 2 (generic)"]


def _load_json(path):
    try:
        return json.loads(path.read_text(encoding="utf8")), None
    except (OSError, json.JSONDecodeError) as exc:
        return None, str(exc)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", help="note draft JSON")
    parser.add_argument("--approvals", help="approved-target manifest; defaults to approved_targets_file in a generic draft")
    parser.add_argument("--note-types", help="note-type configuration; defaults to note_type_config_file in a generic draft")
    args = parser.parse_args()
    draft_path = Path(args.file)
    data, error = _load_json(draft_path)
    if error: print(f"INVALID: {error}", file=sys.stderr); return 1
    approvals = note_types = assessment = None
    if isinstance(data, dict) and data.get("schema_version") == 2:
        root = draft_path.resolve().parent
        approvals_path = Path(args.approvals) if args.approvals else root / data.get("approved_targets_file", "")
        note_types_path = Path(args.note_types) if args.note_types else root / data.get("note_type_config_file", "")
        approvals, approval_error = _load_json(approvals_path)
        note_types, types_error = _load_json(note_types_path)
        if approval_error: print(f"INVALID: approved-target manifest: {approval_error}", file=sys.stderr); return 1
        if types_error: print(f"INVALID: note-type configuration: {types_error}", file=sys.stderr); return 1
        if isinstance(approvals, dict) and isinstance(approvals.get("assessment_file"), str):
            assessment_path = Path(approvals["assessment_file"])
            if not assessment_path.is_absolute(): assessment_path = approvals_path.resolve().parent / assessment_path
            assessment, assessment_error = _load_json(assessment_path)
            if assessment_error: print(f"INVALID: referenced assessment: {assessment_error}", file=sys.stderr); return 1
    problems = errors(data, approvals, note_types, assessment)
    if problems: print("INVALID:\n- " + "\n- ".join(problems), file=sys.stderr); return 1
    print(f"VALID: {args.file} ({len(data['notes'])} note drafts; schema v{data['schema_version']}; status: {data.get('draft_status')})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
