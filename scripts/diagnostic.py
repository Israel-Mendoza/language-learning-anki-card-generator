"""Deterministic preparation and persistence for per-unit learner diagnostics."""

from __future__ import annotations

from typing import Any

try:
    from scripts.workflow_state import record_answer
except ModuleNotFoundError:
    from workflow_state import record_answer


FAMILIARITY_CHOICES = {"active", "passive", "not_known", "unsure", "unknown"}


def prepare_batch(extraction: dict[str, Any], manifest: dict[str, Any], batch_size: int = 8) -> dict[str, Any]:
    """Return the next short batch of candidates without saved learner answers."""
    if batch_size < 1:
        raise ValueError("batch_size must be at least one")
    answered = {answer.get("unit_id") for answer in manifest.get("learner_answers", []) if isinstance(answer, dict)}
    pending = []
    for candidate in extraction.get("candidates", []):
        unit_id = candidate.get("unit_id")
        if unit_id in answered:
            continue
        citation = (candidate.get("citations") or [{}])[0]
        location = ", ".join(part for part in (f"p. {citation.get('printed_page')}" if citation.get("printed_page") is not None else None,
                                                         citation.get("location")) if part)
        row = {
            "unit_id": unit_id,
            "form": candidate.get("form"),
            "construction": candidate.get("construction"),
            "location": location,
            "question": "How familiar are you with this learning unit?",
            "choices": ["active", "passive", "not_known", "unsure", "unknown"],
            "optional_fields": ["correction", "comment", "cognate_assisted"],
        }
        pending.append(row)
    manifest["pending_questions"] = [q for q in manifest.get("pending_questions", []) if q.get("origin") != "diagnostic"]
    manifest["pending_questions"].extend({**row, "origin": "diagnostic", "blocking": True} for row in pending)
    queue = pending[:batch_size]
    return {"batch": queue, "remaining_count": max(0, len(pending) - len(queue)), "total_unanswered": len(pending)}


def record_diagnostic_answer(manifest: dict[str, Any], unit_id: str, familiarity: str,
                             correction: str | None = None, comment: str | None = None,
                             cognate_assisted: bool | None = None) -> None:
    if familiarity not in FAMILIARITY_CHOICES:
        raise ValueError(f"invalid familiarity choice: {familiarity}")
    if cognate_assisted is not None and not isinstance(cognate_assisted, bool):
        raise ValueError("cognate_assisted must be true, false, or omitted")
    response = {"familiarity": familiarity, "correction": correction, "comment": comment,
                "cognate_assisted": cognate_assisted}
    record_answer(manifest, unit_id, response, provenance="learner")
