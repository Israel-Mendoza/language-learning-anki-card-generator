#!/usr/bin/env python3
"""Validate v2/v3 assessment JSON with JSON Schema and cross-field rules."""
import json
import re
import sys
from pathlib import Path

try:
    from scripts.jsonschema_validation import validate_instance
except ModuleNotFoundError:
    from jsonschema_validation import validate_instance

FAMILIARITY_V2 = {"active", "passive", "unknown", "unsure"}
FAMILIARITY_V3 = FAMILIARITY_V2 | {"not_known"}
RECOMMENDATIONS = {"active", "passive", "exclude", "review"}
REVIEW_REASONS = {"verify_source", "assess_familiarity", "verify_register", "evaluate_utility", "verify_frequency", "verify_frame", "resolve_near_synonym"}
UNIT_TYPES = {"lexeme", "fixed_expression", "verb_complement_frame", "verb_preposition_infinitive_frame", "collocation", "other"}
ROOT = Path(__file__).resolve().parents[1]

def errors(d):
    out=[]
    if not isinstance(d,dict): return ["top level must be an object"]
    version=d.get("schema_version")
    if not isinstance(version,int) or version not in {2,3}: return ["schema_version must be 2 or 3"]
    familiarity_values=FAMILIARITY_V2 if version==2 else FAMILIARITY_V3
    direction_values=( {"active","passive","exclude","undetermined"} if version==2 else {"active_recall","passive_recognition","exclude","undetermined"} )
    schema_path=ROOT/"schemas"/("assessment.schema.json" if version==2 else "assessment-v3.schema.json")
    out.extend(validate_instance(d, schema_path))
    for k in ("lesson_id","title","language"):
        if not isinstance(d.get(k),str) or not d[k].strip(): out.append(f"{k} must be a non-empty string")
    if not isinstance(d.get("recommendations_approved"),bool): out.append("recommendations_approved must be boolean")
    elif d.get("recommendations_approved"):
        out.append("recommendations_approved must remain false; explicit target-direction approval belongs in an approved-target manifest")
    if not isinstance(d.get("entries"),list): return out+["entries must be an array"]
    seen=set()
    for i,e in enumerate(d["entries"]):
        p=f"entries[{i}]"
        if not isinstance(e,dict): out.append(p+" must be an object"); continue
        for k in ("expression","learning_unit_type","familiarity","source_status","exercise_evidence","recommendation","recommendation_rationale","review_reasons"):
            if k not in e: out.append(f"{p}.{k} is required")
        if not isinstance(e.get("expression"),str) or not e["expression"].strip(): continue
        key=e["expression"].strip().casefold()
        if key in seen: out.append(f"duplicate expression: {e['expression']}")
        seen.add(key)
        if e.get("familiarity") not in familiarity_values: out.append(f"{p}.familiarity invalid for schema v{version}")
        if e.get("recommendation") not in RECOMMENDATIONS: out.append(f"{p}.recommendation invalid")
        if e.get("learning_unit_type") not in UNIT_TYPES: out.append(f"{p}.learning_unit_type invalid")
        if e.get("source_status") not in {"verified", "unverified", "user_reported", "not_applicable"}: out.append(f"{p}.source_status invalid")
        frame=e.get("grammatical_frame")
        if e.get("learning_unit_type") in {"verb_complement_frame","verb_preposition_infinitive_frame"} and (not isinstance(frame,str) or not frame.strip()): out.append(f"{p}.grammatical_frame required for frame unit")
        ev=e.get("exercise_evidence")
        if not isinstance(ev,dict): out.append(f"{p}.exercise_evidence must be object"); ev={}
        if ev.get("status") not in {"explicitly_tested","lesson_context","not_seen","unknown"}: out.append(f"{p}.exercise_evidence.status invalid")
        citations=ev.get("citations",[])
        if not isinstance(citations,list): citations=[]; out.append(f"{p}.exercise_evidence.citations must be array")
        if ev.get("status")=="explicitly_tested" and not any(isinstance(c,dict) and all(isinstance(c.get(x),str) and c[x].strip() for x in ("source_id","location","evidence")) for c in citations): out.append(f"{p}: explicitly_tested requires concrete source_id, location, and evidence")
        if ev.get("status")=="explicitly_tested" and e.get("source_status")!="verified": out.append(f"{p}: explicitly tested claim requires verified source")
        for dim,allowed in (("frequency",{"common","uncommon","specialized","unknown"}),("register",{"formal","informal","vulgar","neutral","unknown"})):
            v=e.get(dim)
            if not isinstance(v,dict) or v.get("value") not in allowed: out.append(f"{p}.{dim} invalid")
            elif v["value"]!="unknown" and (not isinstance(v.get("rationale"),str) or not v["rationale"].strip() or v.get("basis") not in {"corpus","dictionary","model_estimate","source_explicit","user_reported"}): out.append(f"{p}.{dim} estimate requires rationale and basis")
        annotations=e.get("register_annotations",[])
        if isinstance(annotations,list):
            annotation_forms=set()
            for j,annotation in enumerate(annotations):
                if not isinstance(annotation,dict): continue
                form=annotation.get("form")
                if isinstance(form,str):
                    normalized=" ".join(form.casefold().split())
                    if normalized in annotation_forms: out.append(f"{p}.register_annotations has duplicate form {form!r}")
                    annotation_forms.add(normalized)
                if annotation.get("marker")=="*" and (annotation.get("value")!="informal" or annotation.get("basis")!="source_explicit"):
                    out.append(f"{p}.register_annotations[{j}]: CLE asterisk must be recorded as informal source-explicit register")
        for dim in ("source_presence","learner_utility","production_gap","acquisition_direction"):
            if dim not in e: out.append(f"{p}.{dim} is required")
        if e.get("acquisition_direction") not in direction_values: out.append(f"{p}.acquisition_direction invalid for schema v{version}")
        if e.get("recommendation")=="review":
            rr=e.get("review_reasons")
            if not isinstance(rr,list) or not rr or any(x not in REVIEW_REASONS for x in rr): out.append(f"{p}.review_reasons must contain actionable reasons")
        elif not isinstance(e.get("recommendation_rationale"),str) or not e["recommendation_rationale"].strip(): out.append(f"{p}: active/passive/exclude requires rationale")
        if ev.get("status")=="explicitly_tested" and e.get("recommendation") in {"active","passive"} and e.get("recommendation_basis")==["exercise_evidence"]: out.append(f"{p}: exercise evidence cannot be sole recommendation basis")
        if e.get("source_status")=="unverified" and e.get("source_presence")=="verified": out.append(f"{p}: unverified candidate cannot claim verified source presence")
        if version==3 and d.get("recommendations_approved") is False and e.get("provisional") is not True: out.append(f"{p}: recommendation must remain provisional until target-direction approval")
    if version==3:
        out.extend(_contrast_group_errors(d["entries"]))
    counts=d.get("counts")
    if not isinstance(counts,dict): out.append("counts object is required")
    else:
        actual={r:sum(e.get("recommendation")==r for e in d["entries"] if isinstance(e,dict)) for r in RECOMMENDATIONS}
        if counts!=actual: out.append(f"counts mismatch: expected {actual}, got {counts}")
    return out

def _norm(value):
    return " ".join(re.findall(r"[^\W_]+", value.casefold(), flags=re.UNICODE))

def _contrast_group_errors(entries):
    """Reject multiple active recommendations in an inferred near-synonym group without distinct contexts."""
    adjacency = {}
    by_key = {}
    for index, entry in enumerate(entries):
        if not isinstance(entry, dict) or not isinstance(entry.get("expression"), str):
            continue
        key = _norm(entry["expression"])
        by_key.setdefault(key, []).append(index)
    for index, entry in enumerate(entries):
        if not isinstance(entry, dict):
            continue
        own = _norm(entry.get("expression", ""))
        for synonym in entry.get("near_synonyms", []) if isinstance(entry.get("near_synonyms", []), list) else []:
            if not isinstance(synonym, str):
                continue
            other = _norm(synonym)
            if other and other != own and other in by_key:
                adjacency.setdefault(index, set()).update(by_key[other])
                for peer in by_key[other]:
                    adjacency.setdefault(peer, set()).add(index)
    errors = []
    seen = set()
    for start in adjacency:
        if start in seen:
            continue
        stack, group = [start], set()
        while stack:
            node = stack.pop()
            if node in group:
                continue
            group.add(node); seen.add(node)
            stack.extend(adjacency.get(node, ()))
        active = [i for i in group if entries[i].get("recommendation") == "active" and entries[i].get("acquisition_direction") == "active_recall"]
        if len(active) < 2:
            continue
        contexts = [entries[i].get("alternative_context") for i in active]
        if any(not isinstance(context, str) or not context.strip() for context in contexts) or len({_norm(context) for context in contexts if isinstance(context, str)}) != len(active):
            expressions = ", ".join(entries[i].get("expression", "?") for i in active)
            errors.append(f"near-synonym active targets ({expressions}) require distinct non-empty alternative_context values")
    return errors

def main():
    if len(sys.argv)<2 or len(sys.argv)>3: print("usage: python3 scripts/validate_assessment.py <file> [--legacy]",file=sys.stderr); return 2
    legacy="--legacy" in sys.argv[2:]
    path=Path(sys.argv[1])
    try: d=json.loads(path.read_text(encoding="utf8"))
    except (OSError,json.JSONDecodeError) as ex: print(f"INVALID: {ex}",file=sys.stderr); return 1
    if legacy:
        n=len(d.get("entries",[])) if isinstance(d,dict) else 0
        print(f"LEGACY/PROVISIONAL: {path} ({n} entries); v1 lacks auditable per-claim source citations and separated dimensions; no evidence claims upgraded.")
        return 0
    problems=errors(d)
    if problems: print("INVALID:\n- " + "\n- ".join(problems),file=sys.stderr); return 1
    print(f"VALID: {path} ({len(d['entries'])} entries; schema v{d['schema_version']})"); return 0
if __name__=="__main__": raise SystemExit(main())
