#!/usr/bin/env python3
"""Local, atomic workflow state and versioned artifact helpers."""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


MANIFEST_VERSION = 1
STAGE_ORDER = ("inventory", "extraction", "diagnostic", "assessment", "targets", "drafts", "validation", "approval")


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def atomic_write_json(path: Path, data: dict[str, Any]) -> None:
    """Replace a JSON file atomically, retaining the prior file on failure."""
    path.parent.mkdir(parents=True, exist_ok=True)
    encoded = (json.dumps(data, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    fd, temp_name = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(encoded)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp_name, path)
        # Make the directory entry durable where supported.
        try:
            dir_fd = os.open(path.parent, os.O_RDONLY)
            try:
                os.fsync(dir_fd)
            finally:
                os.close(dir_fd)
        except OSError:
            pass
    except BaseException:
        try:
            os.unlink(temp_name)
        except FileNotFoundError:
            pass
        raise


def new_manifest(lesson_id: str, title: str, language: str, method: str) -> dict[str, Any]:
    now = datetime.now(timezone.utc).isoformat()
    return {
        "manifest_version": MANIFEST_VERSION,
        "lesson": {"lesson_id": lesson_id, "title": title, "language": language, "method": method},
        "created_at": now,
        "updated_at": now,
        "sources": [],
        "stages": {},
        "pending_questions": [],
        "learner_answers": [],
        "answer_history": [],
        "target_decisions": [],
        "drafts": [],
        "validation_results": [],
        "approvals": [],
    }


def load_manifest(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or data.get("manifest_version") != MANIFEST_VERSION:
        raise ValueError(f"unsupported or malformed workflow manifest: {path}")
    return data


def save_manifest(path: Path, data: dict[str, Any]) -> None:
    updated = copy.deepcopy(data)
    updated["updated_at"] = datetime.now(timezone.utc).isoformat()
    atomic_write_json(path, updated)


def register_source(manifest: dict[str, Any], path: Path, source_id: str | None = None) -> dict[str, Any]:
    absolute = path.resolve()
    content_hash = sha256_file(absolute)
    record = {
        "source_id": source_id or "src-" + hashlib.sha256((str(absolute) + content_hash).encode("utf-8")).hexdigest()[:12],
        "path": str(absolute),
        "sha256": content_hash,
        "size_bytes": absolute.stat().st_size,
        "media_type": absolute.suffix.lower().lstrip("."),
        "inspection_status": "pending",
    }
    manifest.setdefault("sources", [])
    for index, existing in enumerate(manifest["sources"]):
        if existing.get("source_id") == record["source_id"]:
            manifest["sources"][index] = record
            break
    else:
        manifest["sources"].append(record)
    return record


def record_answer(manifest: dict[str, Any], unit_id: str, response: Any, provenance: str = "learner") -> None:
    record = {"unit_id": unit_id, "response": copy.deepcopy(response), "provenance": provenance,
              "recorded_at": datetime.now(timezone.utc).isoformat()}
    manifest.setdefault("answer_history", []).append(copy.deepcopy(record))
    answers = manifest.setdefault("learner_answers", [])
    answers[:] = [item for item in answers if item.get("unit_id") != unit_id]
    answers.append(record)
    manifest["pending_questions"] = [q for q in manifest.get("pending_questions", []) if q.get("unit_id") != unit_id]


def record_item(manifest: dict[str, Any], collection: str, item: dict[str, Any]) -> None:
    """Append an auditable target, draft, validation, approval, or question record."""
    if collection not in {"pending_questions", "target_decisions", "drafts", "validation_results", "approvals"}:
        raise ValueError(f"unsupported manifest collection: {collection}")
    manifest.setdefault(collection, []).append(copy.deepcopy(item))


def record_stage(manifest: dict[str, Any], stage: str, output: Path, dependencies: dict[str, str],
                 config_version: str = "1", provider: str | None = None) -> None:
    if stage not in STAGE_ORDER:
        raise ValueError(f"unknown stage: {stage}")
    absolute = output.resolve()
    manifest.setdefault("stages", {})[stage] = {
        "status": "complete", "output": str(absolute), "output_sha256": sha256_file(absolute),
        "dependencies": dict(sorted(dependencies.items())), "config_version": config_version,
        "provider": provider, "completed_at": datetime.now(timezone.utc).isoformat(),
    }


def stage_status(manifest: dict[str, Any], stage: str, current_dependencies: dict[str, str]) -> str:
    record = manifest.get("stages", {}).get(stage)
    if not record:
        return "pending"
    if record.get("status") != "complete":
        return record.get("status", "pending")
    path = Path(record.get("output", ""))
    if not path.is_file() or sha256_file(path) != record.get("output_sha256"):
        return "invalidated"
    if record.get("dependencies", {}) != dict(sorted(current_dependencies.items())):
        return "invalidated"
    return "reusable"


def invalidation_reasons(manifest: dict[str, Any], stage: str, current_dependencies: dict[str, str]) -> list[str]:
    record = manifest.get("stages", {}).get(stage)
    if not record:
        return ["stage has no recorded output"]
    reasons = []
    output = Path(record.get("output", ""))
    if not output.is_file():
        reasons.append("recorded output is missing")
    elif sha256_file(output) != record.get("output_sha256"):
        reasons.append("recorded output content changed")
    before = record.get("dependencies", {})
    after = dict(sorted(current_dependencies.items()))
    for name in sorted(set(before) | set(after)):
        if before.get(name) != after.get(name):
            reasons.append(f"dependency changed: {name}")
    return reasons


def next_action(manifest: dict[str, Any], current_dependencies: dict[str, dict[str, str]] | None = None) -> str:
    if any(question.get("blocking") for question in manifest.get("pending_questions", [])):
        return "resolve_questions"
    current_dependencies = current_dependencies or {}
    for stage in STAGE_ORDER:
        if stage_status(manifest, stage, current_dependencies.get(stage, manifest.get("stages", {}).get(stage, {}).get("dependencies", {}))) != "reusable":
            return stage
    return "complete"


def publish_versioned(source: Path, output_dir: Path, stem: str) -> Path:
    """Copy to a fresh numbered path. Never replace an existing artifact."""
    output_dir.mkdir(parents=True, exist_ok=True)
    suffix = source.suffix
    version = 1
    while True:
        candidate = output_dir / f"{stem}.v{version}{suffix}"
        if not candidate.exists():
            break
        version += 1
    # O_EXCL ensures concurrent publishers cannot clobber a file.
    payload = source.read_bytes()
    fd = os.open(candidate, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o644)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
    except BaseException:
        candidate.unlink(missing_ok=True)
        raise
    return candidate


def cmd_init(args: argparse.Namespace) -> int:
    path = Path(args.manifest)
    if path.exists():
        raise FileExistsError(f"refusing to replace existing manifest: {path}")
    atomic_write_json(path, new_manifest(args.lesson_id, args.title, args.language, args.method))
    print(path)
    return 0


def cmd_status(args: argparse.Namespace) -> int:
    manifest = load_manifest(Path(args.manifest))
    for stage in STAGE_ORDER:
        deps = manifest.get("stages", {}).get(stage, {}).get("dependencies", {})
        print(f"{stage}: {stage_status(manifest, stage, deps)}")
    print(f"next_action: {next_action(manifest)}")
    print(f"pending_questions: {len(manifest.get('pending_questions', []))}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(required=True)
    init = sub.add_parser("init", help="create a new local lesson manifest")
    init.add_argument("manifest")
    init.add_argument("--lesson-id", required=True)
    init.add_argument("--title", required=True)
    init.add_argument("--language", required=True)
    init.add_argument("--method", required=True)
    init.set_defaults(func=cmd_init)
    status = sub.add_parser("status", help="show saved stage status")
    status.add_argument("manifest")
    status.set_defaults(func=cmd_status)
    args = parser.parse_args()
    try:
        return args.func(args)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        parser.exit(2, f"error: {exc}\n")


if __name__ == "__main__":
    raise SystemExit(main())
