#!/usr/bin/env python3
"""Create a new assessment version with CLE asterisk register metadata corrected."""

from __future__ import annotations

import argparse
import copy
import json
import os
import tempfile
from pathlib import Path
from typing import Any

try:
    from scripts.render_assessment import render
    from scripts.validate_assessment import errors as assessment_errors
except ModuleNotFoundError:
    from render_assessment import render
    from validate_assessment import errors as assessment_errors


def _forms(expression: str) -> list[str]:
    return [part.strip() for part in expression.split(" / ") if part.strip()]


def update_assessment(data: dict[str, Any]) -> dict[str, Any]:
    if data.get("schema_version") != 3:
        raise ValueError("CLE register correction requires assessment schema v3")
    updated = copy.deepcopy(data)
    for entry in updated.get("entries", []):
        expression = entry.get("expression", "")
        forms = _forms(expression)
        starred = [form for form in forms if "*" in form]
        if not starred:
            continue
        annotations = []
        for form in forms:
            is_starred = "*" in form
            annotations.append({
                "form": form,
                "value": "informal" if is_starred else "unknown",
                "basis": "source_explicit" if is_starred else "unknown",
                "rationale": (
                    "Visible CLE International asterisk marks colloquial usage under the learner-provided publisher convention."
                    if is_starred else
                    "No asterisk marker is attached to this alternative; its register is not inferred from the absence of a marker."
                ),
                **({"marker": "*"} if is_starred else {}),
            })
        entry["register_annotations"] = annotations
        if len(starred) == len(forms):
            entry["register"] = {
                "value": "informal",
                "rationale": "All listed forms carry the CLE International colloquial marker; per-form evidence is recorded in register_annotations.",
                "basis": "source_explicit",
            }
        else:
            entry["register"] = {
                "value": "unknown",
                "rationale": "This grouped item contains starred colloquial and unmarked alternatives; see register_annotations. Unmarked forms are not assumed neutral.",
                "basis": "source_explicit",
            }
    notes = updated.setdefault("source_notes", [])
    convention_note = (
        "Learner-provided CLE International convention: a trailing asterisk marks the attached vocabulary as colloquial. "
        "Asterisked forms are recorded as informal/source-explicit; the absence of an asterisk is not treated as proof of neutral register."
    )
    found = False
    for index, note in enumerate(notes):
        if "Asterisk footnote markers appear" in note:
            notes[index] = "Visible asterisk markers occur on printed pages 92 and 94. Their colloquial meaning follows the learner-provided CLE International publisher convention; the full footnote text is not visible in these supplied images."
            found = True
        elif "Frequency and register values other than 'unknown' are model estimates" in note:
            notes[index] = "Frequency values other than 'unknown' are model estimates; register provenance is recorded per entry, including visible source markers and learner-provided publisher conventions."
    if not found:
        notes.append("No prior asterisk convention note was replaced; " + convention_note)
    elif convention_note not in notes:
        notes.append(convention_note)
    problems = assessment_errors(updated)
    if problems:
        raise ValueError("updated assessment failed validation: " + "; ".join(problems))
    return updated


def _write_new(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8") as stream:
        stream.write(content)
        stream.flush()
        os.fsync(stream.fileno())


def write_new_version(output_dir: Path, data: dict[str, Any], stem: str = "assessment-cle") -> tuple[Path, Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    version = 1
    while True:
        json_path = output_dir / f"{stem}.v{version}.json"
        markdown_path = output_dir / f"{stem}.v{version}.md"
        if json_path.exists() or markdown_path.exists():
            version += 1
            continue
        # Create JSON exclusively first. Markdown is also exclusive; if it fails, retain the JSON and report it.
        _write_new(json_path, json.dumps(data, ensure_ascii=False, indent=2) + "\n")
        _write_new(markdown_path, render(data))
        return json_path, markdown_path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("assessment", type=Path)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    try:
        data = json.loads(args.assessment.read_text(encoding="utf-8"))
        updated = update_assessment(data)
        json_path, markdown_path = write_new_version(args.output_dir, updated)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        parser.exit(2, f"ERROR: {exc}\n")
    print(f"Wrote validated assessment: {json_path}")
    print(f"Wrote matching Markdown companion: {markdown_path}")
    print("Existing assessments, approvals, and note drafts were not modified.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
