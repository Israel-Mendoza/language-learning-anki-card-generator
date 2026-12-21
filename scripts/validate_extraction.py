#!/usr/bin/env python3
"""Validate evidence-linked extraction records against their source inventory."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

try:
    from scripts.jsonschema_validation import validate_instance
except ModuleNotFoundError:
    from jsonschema_validation import validate_instance


ROOT = Path(__file__).resolve().parents[1]


def validate(data: Any, inventory: Any) -> list[str]:
    errors = []
    errors.extend(validate_instance(data, ROOT / "schemas" / "lesson-extraction.schema.json"))
    if not isinstance(data, dict) or not isinstance(inventory, dict):
        return errors
    if not isinstance(inventory.get("sources"), list):
        return errors + ["inventory must contain a sources array"]
    known = {source.get("source_id"): source for source in inventory["sources"] if isinstance(source, dict)}
    candidates = data.get("candidates", [])
    seen = set()
    for index, candidate in enumerate(candidates if isinstance(candidates, list) else []):
        prefix = f"candidates[{index}]"
        if not isinstance(candidate, dict):
            continue
        unit_id = candidate.get("unit_id")
        if unit_id in seen:
            errors.append(f"{prefix}.unit_id duplicates {unit_id!r}")
        seen.add(unit_id)
        citations = candidate.get("citations", [])
        if not isinstance(citations, list):
            continue
        markers = candidate.get("editorial_markers", [])
        if isinstance(markers, list):
            observed_text = " ".join(cite.get("observed_text", "") for cite in citations if isinstance(cite, dict))
            for marker_index, marker in enumerate(markers):
                if isinstance(marker, dict) and marker.get("marker") == "*" and "*" not in observed_text:
                    errors.append(f"{prefix}.editorial_markers[{marker_index}]: asterisk marker is not present in cited source text")
        if candidate.get("source_presence") == "verified" and not citations:
            errors.append(f"{prefix}: verified source presence requires a citation")
        for cite_index, citation in enumerate(citations):
            cite_prefix = f"{prefix}.citations[{cite_index}]"
            if not isinstance(citation, dict):
                continue
            source_id = citation.get("source_id")
            source = known.get(source_id)
            if source is None:
                errors.append(f"{cite_prefix}: unknown source_id {source_id!r}")
                continue
            page = citation.get("printed_page")
            if source.get("printed_page_status") == "visible" and page != source.get("printed_page"):
                errors.append(f"{cite_prefix}: printed page does not match the inspected inventory")
            if candidate.get("source_presence") == "verified" and source.get("inspection_status") != "inspected":
                errors.append(f"{cite_prefix}: verified source claim points to a source not marked inspected")
        if candidate.get("exercise_evidence") == "explicitly_tested":
            if candidate.get("source_presence") != "verified":
                errors.append(f"{prefix}: explicitly_tested requires verified source presence")
            exercise_cites = [cite for cite in citations if isinstance(cite, dict) and cite.get("evidence_kind") in {"exercise_prompt", "exercise_answer"} and cite.get("observed_text", "").strip()]
            if not exercise_cites:
                errors.append(f"{prefix}: explicitly_tested requires observed exercise prompt/answer citation")
            elif any((known.get(cite.get("source_id")) or {}).get("inspection_status") != "inspected" for cite in exercise_cites):
                errors.append(f"{prefix}: explicitly_tested evidence must point to an inspected source")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("extraction", type=Path)
    parser.add_argument("--inventory", type=Path, help="override inventory_file in extraction JSON")
    args = parser.parse_args()
    try:
        data = json.loads(args.extraction.read_text(encoding="utf-8"))
        inventory_path = args.inventory or (args.extraction.parent / data["inventory_file"])
        inventory = json.loads(inventory_path.read_text(encoding="utf-8"))
        errors = validate(data, inventory)
    except (OSError, ValueError, KeyError, TypeError, json.JSONDecodeError) as exc:
        parser.exit(2, f"ERROR: unable to validate extraction: {exc}\n")
    if errors:
        print("INVALID: extraction has " + str(len(errors)) + " error(s)")
        for error in errors:
            print(f"- {error}")
        return 1
    print(f"VALID: {args.extraction} ({len(data['candidates'])} candidates; {len(data['suggestions'])} model suggestions)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
