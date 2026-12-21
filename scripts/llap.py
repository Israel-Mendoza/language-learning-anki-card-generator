#!/usr/bin/env python3
"""Local CLI for starting, resuming, validating, and reviewing lesson artifacts."""

from __future__ import annotations

import argparse
import copy
import json
import hashlib
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

try:
    from scripts.build_note_drafts import write_versioned
    from scripts.diagnostic import prepare_batch, record_diagnostic_answer
    from scripts.inventory_sources import run as run_inventory
    from scripts.jsonschema_validation import validate_instance
    from scripts.validate_anki_notes import errors as note_errors
    from scripts.validate_assessment import errors as assessment_errors
    from scripts.validate_extraction import validate as extraction_errors
    from scripts.workflow_state import (STAGE_ORDER, load_manifest, new_manifest, next_action,
                                        atomic_write_json, record_item, save_manifest, stage_status)
except ModuleNotFoundError:
    from build_note_drafts import write_versioned
    from diagnostic import prepare_batch, record_diagnostic_answer
    from inventory_sources import run as run_inventory
    from jsonschema_validation import validate_instance
    from validate_anki_notes import errors as note_errors
    from validate_assessment import errors as assessment_errors
    from validate_extraction import validate as extraction_errors
    from workflow_state import (STAGE_ORDER, load_manifest, new_manifest, next_action,
                                atomic_write_json, record_item, save_manifest, stage_status)


ROOT = Path(__file__).resolve().parents[1]
DECISIONS = {"approve", "reject", "request_changes"}


def _read(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _note_context(path: Path, draft: dict) -> tuple[Any, Any, Any]:
    if draft.get("schema_version") != 2:
        return None, None, None
    approvals_path = (path.parent / draft["approved_targets_file"]).resolve()
    config_path = (path.parent / draft["note_type_config_file"]).resolve()
    approvals, config = _read(approvals_path), _read(config_path)
    assessment_path = Path(approvals["assessment_file"])
    if not assessment_path.is_absolute():
        assessment_path = approvals_path.parent / assessment_path
    return approvals, config, _read(assessment_path)


def validate_artifact(kind: str, path: Path) -> list[str]:
    data = _read(path)
    if kind == "assessment":
        return assessment_errors(data)
    if kind == "extraction":
        inventory_path = path.parent / data["inventory_file"]
        return extraction_errors(data, _read(inventory_path))
    if kind == "inventory":
        return validate_instance(data, ROOT / "schemas" / "source-inventory.schema.json")
    if kind == "drafts":
        if data.get("schema_version") == 1:
            return note_errors(data)
        approvals, config, assessment = _note_context(path, data)
        return note_errors(data, approvals, config, assessment)
    raise ValueError(f"unsupported artifact kind: {kind}")


def cmd_start(args: argparse.Namespace) -> int:
    directory = Path(args.session_dir)
    directory.mkdir(parents=True, exist_ok=True)
    manifest_path = directory / "manifest.json"
    if manifest_path.exists():
        raise FileExistsError(f"session already exists: {manifest_path}")
    manifest = new_manifest(args.lesson_id, args.title, args.language, args.method)
    atomic_write_json(manifest_path, manifest)
    print(f"Started lesson session: {manifest_path}")
    print("Next action: supply lesson images, then run source inventory.")
    return 0


def status_text(path: Path) -> str:
    manifest = load_manifest(path)
    rows = [f"Lesson: {manifest['lesson']['lesson_id']} — {manifest['lesson']['title']}",
            f"Language/method: {manifest['lesson']['language']} — {manifest['lesson']['method']}",
            f"Sources: {len(manifest.get('sources', []))}"]
    for stage in STAGE_ORDER:
        deps = manifest.get("stages", {}).get(stage, {}).get("dependencies", {})
        rows.append(f"{stage}: {stage_status(manifest, stage, deps)}")
    blockers = sum(bool(question.get("blocking")) for question in manifest.get("pending_questions", []))
    rows.append(f"Pending questions: {len(manifest.get('pending_questions', []))} ({blockers} blocking)")
    rows.append(f"Next action: {next_action(manifest)}")
    return "\n".join(rows)


def cmd_status(args: argparse.Namespace) -> int:
    print(status_text(Path(args.manifest)))
    return 0


def cmd_resume(args: argparse.Namespace) -> int:
    print(status_text(Path(args.manifest)))
    return 0


def cmd_validate(args: argparse.Namespace) -> int:
    manifest_path = Path(args.manifest)
    manifest = load_manifest(manifest_path)
    failures = []
    stage_kinds = {"inventory": "inventory", "extraction": "extraction", "assessment": "assessment", "drafts": "drafts"}
    selected = [args.stage] if args.stage else list(stage_kinds)
    for stage in selected:
        item = manifest.get("stages", {}).get(stage)
        if not item:
            print(f"{stage}: no saved artifact")
            continue
        path = Path(item["output"])
        problems = validate_artifact(stage_kinds[stage], path)
        record_item(manifest, "validation_results", {"stage": stage, "artifact": str(path.resolve()),
                                                       "result": "invalid" if problems else "valid",
                                                       "findings": problems,
                                                       "validated_at": datetime.now(timezone.utc).isoformat()})
        if problems:
            failures.extend((stage, problem) for problem in problems)
            print(f"{stage}: INVALID ({len(problems)} finding(s))")
            for problem in problems:
                print(f"  - {problem}")
        else:
            print(f"{stage}: VALID {path}")
    save_manifest(manifest_path, manifest)
    return 1 if failures else 0


def cmd_inventory(args: argparse.Namespace) -> int:
    return run_inventory(args)


def cmd_diagnostic(args: argparse.Namespace) -> int:
    manifest_path = Path(args.manifest)
    manifest = load_manifest(manifest_path)
    extraction_path = Path(args.extraction)
    problems = validate_artifact("extraction", extraction_path)
    if problems:
        raise ValueError("extraction must pass validation before diagnostic: " + "; ".join(problems))
    extraction = _read(extraction_path)
    result = prepare_batch(extraction, manifest, args.batch_size)
    save_manifest(manifest_path, manifest)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


def cmd_answer(args: argparse.Namespace) -> int:
    manifest_path = Path(args.manifest)
    manifest = load_manifest(manifest_path)
    known = {item.get("unit_id") for item in manifest.get("pending_questions", [])}
    known.update(item.get("unit_id") for item in manifest.get("learner_answers", []))
    if args.unit_id not in known:
        raise ValueError("unit_id is not present in a pending question or saved answer")
    record_diagnostic_answer(manifest, args.unit_id, args.familiarity,
                             correction=args.correction, comment=args.comment,
                             cognate_assisted=args.cognate_assisted)
    save_manifest(manifest_path, manifest)
    print(f"Saved one learner response for {args.unit_id}.")
    return 0


def cmd_approve_targets(args: argparse.Namespace) -> int:
    manifest_path = Path(args.manifest)
    state = load_manifest(manifest_path)
    assessment_path = Path(args.assessment).resolve()
    assessment = _read(assessment_path)
    problems = assessment_errors(assessment)
    if problems:
        raise ValueError("assessment is invalid: " + "; ".join(problems))
    if assessment.get("schema_version") != 3 or assessment.get("lesson_id") != state["lesson"]["lesson_id"]:
        raise ValueError("target approvals require a matching schema-v3 assessment")
    decisions = _read(Path(args.decisions))
    if not isinstance(decisions, list) or not decisions:
        raise ValueError("decision file must be a non-empty array of target/direction pairs")
    entries = {entry["expression"]: entry for entry in assessment["entries"]}
    seen = set()
    for decision in decisions:
        if not isinstance(decision, dict):
            raise ValueError("each target decision must be an object with target and direction")
        target, direction = decision.get("target"), decision.get("direction")
        pair = (target, direction)
        if pair in seen:
            raise ValueError(f"duplicate target decision: {pair}")
        seen.add(pair)
        entry = entries.get(target)
        expected_direction = {"active": "active_recall", "passive": "passive_recognition"}.get(entry.get("recommendation")) if entry else None
        if entry is None or entry.get("acquisition_direction") != direction or expected_direction != direction:
            raise ValueError(f"decision is not a recommended target/direction in assessment: {pair}")
    approval = {"schema_version": 1, "lesson_id": assessment["lesson_id"],
                "assessment_file": os.path.relpath(assessment_path, Path(args.output_dir).resolve()), "approval_status": "user_approved",
                "approved_by": args.approved_by, "approved_at": datetime.now(timezone.utc).isoformat(),
                "targets": decisions}
    schema_errors = validate_instance(approval, ROOT / "schemas" / "approved-targets.schema.json")
    if schema_errors:
        raise ValueError("approval manifest invalid: " + "; ".join(schema_errors))
    out = Path(args.output_dir)
    path = write_versioned(out, approval, stem="approved-targets")
    record_item(state, "target_decisions", {"path": str(path.resolve()), "assessment_file": str(assessment_path),
                                             "targets": decisions, "approved_by": args.approved_by,
                                             "approved_at": approval["approved_at"]})
    save_manifest(manifest_path, state)
    print(f"Approved target/direction manifest: {path}")
    return 0


def card_pairs(draft: dict) -> list[tuple[str, str]]:
    return [(note["target"], note["direction"]) for note in draft["notes"]]


def latest_reviews(manifest: dict, draft_path: Path) -> dict[tuple[str, str], dict]:
    latest = {}
    digest = hashlib.sha256(draft_path.read_bytes()).hexdigest()
    for record in manifest.get("approvals", []):
        if (record.get("draft_path") == str(draft_path.resolve()) and record.get("record_type") == "card_review"
                and record.get("draft_sha256") == digest):
            latest[(record.get("target"), record.get("direction"))] = record
    return latest


def cmd_review(args: argparse.Namespace) -> int:
    manifest_path = Path(args.manifest)
    state = load_manifest(manifest_path)
    draft_path = Path(args.draft).resolve()
    draft = _read(draft_path)
    problems = validate_artifact("drafts", draft_path)
    if problems:
        raise ValueError("draft must pass validation before recording a review: " + "; ".join(problems))
    problems = validate_artifact("drafts", draft_path)
    if problems:
        raise ValueError("draft must pass validation before review: " + "; ".join(problems))
    reviews = latest_reviews(state, draft_path)
    print(f"Draft review: {draft_path}")
    shown = 0
    for index, note in enumerate(draft["notes"], 1):
        pair = (note["target"], note["direction"])
        if args.target and note["target"] != args.target:
            continue
        decision = reviews.get(pair, {}).get("decision", "pending")
        print(f"{index}. [{decision}] {note['target']} — {note['direction']} ({note['note_type']})")
        print(json.dumps(note["fields"], ensure_ascii=False, indent=2))
        shown += 1
    if args.target and not shown:
        raise ValueError(f"target not present in draft: {args.target}")
    pending = sum(reviews.get(pair, {}).get("decision") != "approve" for pair in card_pairs(draft))
    print(f"Cards without final approval: {pending}")
    return 0


def cmd_record_review(args: argparse.Namespace) -> int:
    manifest_path = Path(args.manifest)
    state = load_manifest(manifest_path)
    draft_path = Path(args.draft).resolve()
    draft = _read(draft_path)
    if args.decision not in DECISIONS:
        raise ValueError(f"decision must be one of {sorted(DECISIONS)}")
    if (args.target, args.direction) not in card_pairs(draft):
        raise ValueError("review target/direction pair is not present in this draft")
    record_item(state, "approvals", {"record_type": "card_review", "draft_path": str(draft_path),
                                      "draft_sha256": __import__("hashlib").sha256(draft_path.read_bytes()).hexdigest(),
                                      "target": args.target, "direction": args.direction,
                                      "decision": args.decision, "reviewer": args.reviewer,
                                      "comment": args.comment, "recorded_at": datetime.now(timezone.utc).isoformat()})
    save_manifest(manifest_path, state)
    print(f"Recorded {args.decision} for {args.target} ({args.direction}).")
    return 0


def cmd_finalize_review(args: argparse.Namespace) -> int:
    manifest_path = Path(args.manifest)
    state = load_manifest(manifest_path)
    draft_path = Path(args.draft).resolve()
    draft = _read(draft_path)
    problems = validate_artifact("drafts", draft_path)
    if problems:
        raise ValueError("draft must pass validation before approval: " + "; ".join(problems))
    reviews = latest_reviews(state, draft_path)
    pairs = card_pairs(draft)
    if any(reviews.get(pair, {}).get("decision") != "approve" for pair in pairs):
        raise ValueError("every card must have a latest approve decision before batch approval")
    approved = copy.deepcopy(draft)
    approved["draft_status"] = "approved"
    approved["approval_record"] = {"review_type": "human_linguistic_review", "result": "passed",
                                    "notes_reviewed": len(pairs), "approved_by": args.approved_by,
                                    "date": datetime.now(timezone.utc).date().isoformat(),
                                    "statement": args.statement}
    output_dir = Path(args.output_dir).resolve()
    for reference_key in ("approved_targets_file", "note_type_config_file"):
        referenced = (draft_path.parent / draft[reference_key]).resolve()
        approved[reference_key] = __import__("os").path.relpath(referenced, output_dir)
    approvals, config, assessment = _note_context(draft_path, draft)
    if note_errors(approved, approvals, config, assessment):
        # Re-check with references relative to final location and loaded content.
        final_approvals = _read((output_dir / approved["approved_targets_file"]).resolve())
        final_config = _read((output_dir / approved["note_type_config_file"]).resolve())
        final_assessment_path = Path(final_approvals["assessment_file"])
        if not final_assessment_path.is_absolute():
            final_assessment_path = (output_dir / approved["approved_targets_file"]).resolve().parent / final_assessment_path
        final_assessment = _read(final_assessment_path)
        problems = note_errors(approved, final_approvals, final_config, final_assessment)
        if problems:
            raise ValueError("approved draft failed final validation: " + "; ".join(problems))
    output_path = write_versioned(output_dir, approved, stem=draft_path.stem + "-approved")
    record_item(state, "approvals", {"record_type": "batch_review", "source_draft": str(draft_path),
                                      "approved_draft": str(output_path.resolve()), "decision": "approve",
                                      "approved_by": args.approved_by, "recorded_at": datetime.now(timezone.utc).isoformat()})
    save_manifest(manifest_path, state)
    print(f"Approved draft version: {output_path}; no Anki import occurred.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    start = sub.add_parser("start", help="create a new local lesson session")
    start.add_argument("session_dir")
    for name in ("lesson_id", "title", "language", "method"):
        start.add_argument("--" + name.replace("_", "-"), required=True)
    start.set_defaults(func=cmd_start)
    for name, handler in (("status", cmd_status), ("resume", cmd_resume)):
        item = sub.add_parser(name, help=f"{name} saved lesson state")
        item.add_argument("manifest")
        item.set_defaults(func=handler)
    validation = sub.add_parser("validate", help="validate saved stage artifacts")
    validation.add_argument("manifest")
    validation.add_argument("--stage", choices=["inventory", "extraction", "assessment", "drafts"])
    validation.set_defaults(func=cmd_validate)
    inventory = sub.add_parser("inventory", help="inventory lesson images and update the manifest")
    inventory.add_argument("manifest"); inventory.add_argument("sources", nargs="+")
    inventory.add_argument("--output-dir", default="output/source-inventories"); inventory.add_argument("--inspection-json")
    inventory.set_defaults(func=cmd_inventory)
    diagnostic = sub.add_parser("diagnostic", help="show the next short familiarity batch")
    diagnostic.add_argument("manifest"); diagnostic.add_argument("extraction"); diagnostic.add_argument("--batch-size", type=int, default=8)
    diagnostic.set_defaults(func=cmd_diagnostic)
    answer = sub.add_parser("answer", help="save one per-unit familiarity response")
    answer.add_argument("manifest"); answer.add_argument("unit_id"); answer.add_argument("familiarity", choices=["active", "passive", "not_known", "unsure", "unknown"])
    answer.add_argument("--correction"); answer.add_argument("--comment"); answer.add_argument("--cognate-assisted", action=argparse.BooleanOptionalAction, default=None)
    answer.set_defaults(func=cmd_answer)
    target = sub.add_parser("approve-targets", help="record explicit approved target/direction pairs")
    target.add_argument("manifest"); target.add_argument("assessment"); target.add_argument("decisions")
    target.add_argument("--approved-by", required=True); target.add_argument("--output-dir", required=True)
    target.set_defaults(func=cmd_approve_targets)
    review = sub.add_parser("review", help="show a validated draft one card at a time")
    review.add_argument("manifest"); review.add_argument("draft"); review.add_argument("--target", help="show one target only"); review.set_defaults(func=cmd_review)
    decision = sub.add_parser("record-review", help="record one user's card-level decision")
    decision.add_argument("manifest"); decision.add_argument("draft"); decision.add_argument("target"); decision.add_argument("direction", choices=["active_recall", "passive_recognition"])
    decision.add_argument("decision", choices=sorted(DECISIONS)); decision.add_argument("--reviewer", required=True); decision.add_argument("--comment", default="")
    decision.set_defaults(func=cmd_record_review)
    finalize = sub.add_parser("finalize-review", help="publish a newly versioned approved batch")
    finalize.add_argument("manifest"); finalize.add_argument("draft"); finalize.add_argument("--approved-by", required=True)
    finalize.add_argument("--statement", required=True); finalize.add_argument("--output-dir", required=True)
    finalize.set_defaults(func=cmd_finalize_review)
    args = parser.parse_args()
    try:
        return args.func(args)
    except (OSError, ValueError, KeyError, TypeError, json.JSONDecodeError) as exc:
        parser.exit(2, f"ERROR: {exc}\n")


if __name__ == "__main__":
    raise SystemExit(main())
