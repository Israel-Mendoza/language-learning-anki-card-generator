#!/usr/bin/env python3
"""Inventory supplied lesson images without editing the source files."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import tempfile
from pathlib import Path
from typing import Any

try:
    from scripts.jsonschema_validation import validate_instance
    from scripts.workflow_state import load_manifest, record_stage, register_source, save_manifest, sha256_file
except ModuleNotFoundError:
    from jsonschema_validation import validate_instance
    from workflow_state import load_manifest, record_stage, register_source, save_manifest, sha256_file


IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tif", ".tiff", ".gif"}


def image_dimensions(path: Path) -> tuple[int, int] | None:
    """Read dimensions for PNG, GIF, BMP and JPEG from headers using stdlib only."""
    try:
        with path.open("rb") as stream:
            head = stream.read(32)
            if head.startswith(b"\x89PNG\r\n\x1a\n") and len(head) >= 24:
                return int.from_bytes(head[16:20], "big"), int.from_bytes(head[20:24], "big")
            if head[:6] in {b"GIF87a", b"GIF89a"}:
                return int.from_bytes(head[6:8], "little"), int.from_bytes(head[8:10], "little")
            if head.startswith(b"BM") and len(head) >= 26:
                return abs(int.from_bytes(head[18:22], "little", signed=True)), abs(int.from_bytes(head[22:26], "little", signed=True))
            if head.startswith(b"\xff\xd8"):
                stream.seek(2)
                while marker := stream.read(1):
                    if marker != b"\xff":
                        continue
                    while (marker := stream.read(1)) == b"\xff":
                        pass
                    if not marker:
                        break
                    code = marker[0]
                    if code in {0xD8, 0xD9} or 0xD0 <= code <= 0xD7:
                        continue
                    length_bytes = stream.read(2)
                    if len(length_bytes) != 2:
                        break
                    length = int.from_bytes(length_bytes, "big")
                    if code in {0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF}:
                        body = stream.read(5)
                        if len(body) == 5:
                            return int.from_bytes(body[3:5], "big"), int.from_bytes(body[1:3], "big")
                        break
                    stream.seek(length - 2, 1)
    except (OSError, ValueError):
        return None
    return None


def natural_key(path: Path) -> list[Any]:
    return [int(part) if part.isdigit() else part.casefold() for part in re.split(r"(\d+)", path.name)]


def sequence_number(path: Path) -> int | None:
    numbers = re.findall(r"\d+", path.stem)
    return int(numbers[-1]) if numbers else None


def collect_paths(supplied: list[Path]) -> list[Path]:
    found = []
    for item in supplied:
        if item.is_dir():
            found.extend(sorted((p for p in item.iterdir() if p.is_file() and p.suffix.lower() in IMAGE_EXTENSIONS), key=natural_key))
        elif item.is_file() and item.suffix.lower() in IMAGE_EXTENSIONS:
            found.append(item)
        else:
            raise ValueError(f"not a supported image file or directory: {item}")
    result, seen = [], set()
    for path in found:
        resolved = path.resolve()
        if resolved not in seen:
            seen.add(resolved)
            result.append(resolved)
    return result


def build_inventory(paths: list[Path]) -> dict[str, Any]:
    entries = []
    first_by_hash: dict[str, str] = {}
    for path in paths:
        absolute = path.resolve()
        digest = sha256_file(absolute)
        source_id = "src-" + hashlib.sha256((str(absolute) + digest).encode("utf-8")).hexdigest()[:12]
        dimensions = image_dimensions(absolute)
        entry = {
            "source_id": source_id,
            "path": str(absolute),
            "filename": absolute.name,
            "sha256": digest,
            "size_bytes": absolute.stat().st_size,
            "media_type": absolute.suffix.lower().lstrip("."),
            "dimensions_px": list(dimensions) if dimensions else None,
            "printed_page": None,
            "printed_page_status": "not_inspected",
            "inspection_status": "pending" if dimensions else "needs_review",
            "flags": [],
        }
        if digest in first_by_hash:
            entry["flags"].append({"type": "exact_duplicate", "duplicate_of": first_by_hash[digest]})
        else:
            first_by_hash[digest] = source_id
        if dimensions is None:
            entry["flags"].append({"type": "dimensions_unavailable", "message": "Image header was not recognized; inspect readability manually."})
        entries.append(entry)

    numbered = [(index, sequence_number(Path(item["filename"])), item) for index, item in enumerate(entries)]
    if len(numbered) > 1 and all(number is not None for _, number, _ in numbered):
        observed = [number for _, number, _ in numbered]
        expected = sorted(observed)
        if observed != expected:
            for index, current, _ in numbered:
                if current != expected[index]:
                    entries[index]["flags"].append({"type": "filename_order_mismatch", "message": "Natural filename sequence differs from the listed order."})
        if len(set(observed)) == len(observed):
            gaps = sorted(set(range(min(observed), max(observed) + 1)) - set(observed))
            if gaps:
                for item in entries:
                    item["flags"].append({"type": "possible_sequence_gap", "missing_sequence_numbers": gaps})
    return {"inventory_version": 1, "source_count": len(entries), "sources": entries}


def apply_visual_inspection(inventory: dict[str, Any], observations: list[dict[str, Any]]) -> dict[str, Any]:
    """Add explicitly observed page and readability facts without changing filenames/order."""
    updated = json.loads(json.dumps(inventory))
    by_id = {entry["source_id"]: entry for entry in updated["sources"]}
    for observation in observations:
        source_id = observation.get("source_id")
        if source_id not in by_id:
            raise ValueError(f"inspection references unknown source_id: {source_id}")
        entry = by_id[source_id]
        readability = observation.get("readability")
        if readability not in {"readable", "unreadable", "uncertain"}:
            raise ValueError(f"invalid readability for {source_id}: {readability}")
        printed_page = observation.get("printed_page")
        page_status = observation.get("printed_page_status")
        if page_status not in {"visible", "not_visible", "uncertain"}:
            raise ValueError(f"invalid printed_page_status for {source_id}: {page_status}")
        if (page_status == "visible") != (printed_page is not None):
            raise ValueError(f"printed_page must be set only when page_status is visible ({source_id})")
        if printed_page is not None and not isinstance(printed_page, (int, str)):
            raise ValueError(f"printed_page must be text or an integer ({source_id})")
        entry["printed_page"] = printed_page
        entry["printed_page_status"] = page_status
        entry["inspection_status"] = {"readable": "inspected", "unreadable": "unreadable", "uncertain": "needs_review"}[readability]
        entry["flags"] = [flag for flag in entry["flags"] if flag["type"] != "readability_issue"]
        if readability != "readable":
            entry["flags"].append({"type": "readability_issue", "message": observation.get("notes", f"Image marked {readability} during visual inspection.")})
        elif observation.get("notes"):
            entry["inspection_notes"] = observation["notes"]
        for issue in observation.get("image_issues", []):
            if issue not in {"blurred", "cut_off"}:
                raise ValueError(f"unsupported image issue for {source_id}: {issue}")
            entry["flags"].append({"type": issue, "message": observation.get("notes", f"Visual inspection marked image {issue.replace('_', ' ')}.")})

    entries = updated["sources"]
    pages = [entry["printed_page"] for entry in entries]
    if len(entries) > 1 and all(isinstance(page, int) for page in pages) and pages != sorted(pages):
        message = "Observed printed page order differs from source order: " + ", ".join(str(page) for page in pages)
        for entry in entries:
            if not any(flag["type"] == "page_order_mismatch" for flag in entry["flags"]):
                entry["flags"].append({"type": "page_order_mismatch", "message": message})
    return updated


def blocking_questions(inventory: dict[str, Any]) -> list[dict[str, Any]]:
    questions = []
    for entry in inventory["sources"]:
        source_id = entry["source_id"]
        if entry["inspection_status"] in {"unreadable", "needs_review"}:
            questions.append({
                "question_id": f"source-readability:{source_id}", "unit_id": source_id, "origin": "inventory",
                "question": f"The image {entry['filename']} is not confirmed readable. Can you provide a clearer image or confirm this page may be skipped?",
                "blocking": True,
            })
    for entry in inventory["sources"]:
        for flag in entry["flags"]:
            if flag["type"] == "possible_sequence_gap":
                gaps = ", ".join(str(number) for number in flag["missing_sequence_numbers"])
                question_id = "source-sequence-gap:" + ":".join(map(str, flag["missing_sequence_numbers"]))
                questions.append({
                    "question_id": question_id, "unit_id": question_id, "origin": "inventory", "blocking": True,
                    "question": f"The filenames suggest page number(s) {gaps} may be missing. Were these pages omitted intentionally, or can you provide them?",
                })
                break
    # Multiple source rows can repeat one sequence-gap flag; keep a single question.
    return list({item["question_id"]: item for item in questions}.values())


def write_new_version(directory: Path, data: dict[str, Any]) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    encoded = (json.dumps(data, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    fd, temp_name = tempfile.mkstemp(prefix=".inventory-", suffix=".tmp", dir=directory)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(encoded)
            stream.flush()
            os.fsync(stream.fileno())
        version = 1
        while True:
            path = directory / f"source-inventory.v{version}.json"
            try:
                os.link(temp_name, path)
                return path
            except FileExistsError:
                version += 1
    finally:
        Path(temp_name).unlink(missing_ok=True)


def run(args: argparse.Namespace) -> int:
    manifest_path = Path(args.manifest)
    manifest = load_manifest(manifest_path)
    paths = collect_paths([Path(p) for p in args.sources])
    if not paths:
        raise ValueError("no supported images found")
    inventory = build_inventory(paths)
    if args.inspection_json:
        inspection_data = json.loads(Path(args.inspection_json).read_text(encoding="utf-8"))
        inventory = apply_visual_inspection(inventory, inspection_data.get("observations", []))
    schema = Path(__file__).resolve().parents[1] / "schemas" / "source-inventory.schema.json"
    errors = validate_instance(inventory, schema)
    if inventory["source_count"] != len(inventory["sources"]):
        errors.append("source_count does not match sources length")
    if errors:
        raise ValueError("inventory validation failed: " + "; ".join(errors))
    inventory_path = write_new_version(Path(args.output_dir), inventory)
    manifest["sources"] = []
    for entry in inventory["sources"]:
        record = register_source(manifest, Path(entry["path"]), entry["source_id"])
        record.update({key: entry[key] for key in ("filename", "dimensions_px", "printed_page", "printed_page_status", "inspection_status", "flags")})
        if "inspection_notes" in entry:
            record["inspection_notes"] = entry["inspection_notes"]
    manifest["pending_questions"] = [q for q in manifest.get("pending_questions", []) if q.get("origin") != "inventory"]
    manifest["pending_questions"].extend(blocking_questions(inventory))
    record_stage(manifest, "inventory", inventory_path, {entry["source_id"]: entry["sha256"] for entry in inventory["sources"]}, config_version="inventory-v1")
    save_manifest(manifest_path, manifest)
    print(f"Inventory: {inventory_path} ({len(paths)} images)")
    for entry in inventory["sources"]:
        if entry["flags"]:
            print(f"{entry['filename']}: " + "; ".join(flag["type"] for flag in entry["flags"]))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", help="existing workflow manifest")
    parser.add_argument("sources", nargs="+", help="image files or directories; originals are read only")
    parser.add_argument("--output-dir", default="output/source-inventories", help="directory for versioned inventory JSON")
    parser.add_argument("--inspection-json", help="explicit visual observations keyed by source_id")
    args = parser.parse_args()
    try:
        return run(args)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        parser.exit(2, f"error: {exc}\n")


if __name__ == "__main__":
    raise SystemExit(main())
