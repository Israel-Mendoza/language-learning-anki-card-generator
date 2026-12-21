#!/usr/bin/env python3
"""Render a deterministic Markdown companion from a validated assessment JSON."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

try:
    from scripts.validate_assessment import errors
except ModuleNotFoundError:
    from validate_assessment import errors


def esc(value: object) -> str:
    return str(value if value is not None else "—").replace("|", "\\|").replace("\n", " ")


def render(data: dict) -> str:
    counts = data["counts"]
    status = "Recommendations remain provisional pending explicit target-direction approval." if not data["recommendations_approved"] else ""
    lines = [f"# {data['title']}", "", f"- Lesson ID: `{data['lesson_id']}`", f"- Language: {data['language']}", f"- Schema: v{data['schema_version']}", f"- {status}", "", "## Recommendation counts", "", "| Active | Passive | Exclude | Review | Total |", "|---:|---:|---:|---:|---:|", f"| {counts['active']} | {counts['passive']} | {counts['exclude']} | {counts['review']} | {len(data['entries'])} |", "", "## Learning units", "", "| # | Unit / construction | Familiarity | Source | Exercise | Frequency | Register | Register by form | Direction | Recommendation | Rationale |", "|---:|---|---|---|---|---|---|---|---|---|---|"]
    for index, entry in enumerate(data["entries"], start=1):
        citations = entry.get("exercise_evidence", {}).get("citations", [])
        source = "; ".join(f"{cite.get('source_id')} {cite.get('location')}" for cite in citations) or "—"
        unit = entry["expression"]
        if entry.get("grammatical_frame"):
            unit += " — " + entry["grammatical_frame"]
        register_details = "; ".join(f"{item['form']}: {item['value']}" for item in entry.get("register_annotations", [])) or "—"
        lines.append("| " + " | ".join(esc(value) for value in (
            index, unit, entry["familiarity"], source, entry["exercise_evidence"]["status"],
            entry["frequency"]["value"], entry["register"]["value"], register_details, entry["acquisition_direction"],
            entry["recommendation"], entry.get("recommendation_rationale") or "; ".join(entry.get("review_reasons", [])),
        )) + " |")
    lines.extend(["", "## Source notes", ""])
    lines.extend(f"- {note}" for note in data.get("source_notes", []))
    if not data.get("source_notes"):
        lines.append("- No source notes recorded.")
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("assessment", type=Path)
    parser.add_argument("--output", type=Path, help="new Markdown path; refuses to overwrite")
    args = parser.parse_args()
    try:
        data = json.loads(args.assessment.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        parser.exit(2, f"ERROR: {exc}\n")
    errors_found = errors(data)
    if errors_found:
        parser.exit(1, "INVALID assessment:\n" + "\n".join(f"- {error}" for error in errors_found) + "\n")
    markdown = render(data)
    target = args.output or args.assessment.with_suffix(".md")
    try:
        with target.open("x", encoding="utf-8") as stream:
            stream.write(markdown)
    except FileExistsError:
        parser.exit(2, f"ERROR: refusing to overwrite existing Markdown artifact: {target}\n")
    print(f"Wrote {target}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
