"""User edit operations. Each saved batch becomes one new project revision.

Scopes are kept distinct (handoff §12.2):
  * interpretation edits  — clause wording, readings, review marks
  * segmentation edits    — phrase boundaries
  * context corrections   — declared key (audio unchanged)
  * musical variants      — engine.variations (audio changes; new version)

No edit rewrites a user's wording; staleness is derived on analysis.
"""

from __future__ import annotations

import copy
from typing import Any

from .analysis import analyze_version, snapshot_for, span_label
from .models import Clause, ClauseRevision, ContextRegion, Narrative, Project, Span
from .rational import parse_q
from . import theory


class EditError(ValueError):
    def __init__(self, field: str, message: str):
        super().__init__(message)
        self.field = field
        self.message = message


def apply_ops(project: Project, version_id: str, ops: list[dict[str, Any]]) -> list[str]:
    """Apply edit ops in place (caller saves). Returns human summaries."""
    try:
        version = project.version(version_id)
    except KeyError:
        raise EditError("version_id", f"unknown version {version_id}")
    new_rev = project.revision + 1
    summaries = []
    for i, op in enumerate(ops):
        kind = op.get("op")
        f = f"ops[{i}]"
        if kind == "edit_clause":
            narr = _narrative(version, op.get("narrative_id"), f)
            cl = _clause(narr, op.get("clause_id"), f)
            text = (op.get("text") or "").strip()
            if not text:
                raise EditError(f"{f}.text", "clause text cannot be empty")
            if text != cl.text:
                note = op.get("note", "")
                cl.history.append(ClauseRevision(text=text, origin="user_authored", revision=new_rev, note=note))
                cl.text = text
                cl.origin = "user_authored"
                summaries.append(f"edited clause {cl.id} in {narr.id}")
        elif kind == "add_narrative":
            base = _narrative(version, op.get("from_narrative_id"), f)
            nid = _fresh_id({n.id for n in version.narratives}, "reading-user")
            clauses = [Clause(id=c.id, text=c.text, interpretation_ids=list(c.interpretation_ids),
                              refers_back_to=list(c.refers_back_to), origin="user_authored",
                              history=[ClauseRevision(text=c.text, origin="user_authored", revision=new_rev,
                                                      note=f"copied from {base.id} as a starting point")])
                       for c in base.clauses]
            version.narratives.append(Narrative(id=nid, title=op.get("title") or "My reading",
                                                mode="musical_metaphor", origin="user_authored", clauses=clauses))
            version.active_narrative_id = nid
            summaries.append(f"added reading {nid}")
        elif kind == "start_reading":
            _start_reading(project, version, new_rev, op.get("title") or "My reading")
            summaries.append("started a reading from the structural account")
        elif kind == "set_active_narrative":
            narr = _narrative(version, op.get("narrative_id"), f)
            version.active_narrative_id = narr.id
            summaries.append(f"active reading → {narr.id}")
        elif kind == "rename_narrative":
            narr = _narrative(version, op.get("narrative_id"), f)
            narr.title = (op.get("title") or narr.title).strip()
            summaries.append(f"renamed {narr.id}")
        elif kind == "mark_reviewed":
            it = next((x for x in version.interpretations if x.id == op.get("interpretation_id")), None)
            if it is None:
                raise EditError(f"{f}.interpretation_id", "unknown interpretation")
            by_obs = {o["id"]: o for o in analyze_version(project, version)["observations"]}
            it.evidence_snapshot = snapshot_for(it.observation_ids, by_obs)
            it.observation_ids = [o for o in it.observation_ids if o in by_obs]
            it.snapshot_revision = new_rev
            it.review_status = "reviewed"
            summaries.append(f"reviewed {it.id} against current evidence")
        elif kind == "set_phrase_boundaries":
            _set_boundaries(project, version, op.get("boundaries"), f)
            summaries.append("edited phrase boundaries")
        elif kind == "set_key":
            _set_key(version, op, f, new_rev)
            summaries.append("corrected key context")
        elif kind == "set_active_version":
            project.version(op.get("target_version_id"))
            project.active_version_id = op["target_version_id"]
            summaries.append(f"active version → {op['target_version_id']}")
        else:
            raise EditError(f"{f}.op", f"unknown operation {kind!r}")
    return summaries


def _fresh_id(used: set[str], prefix: str) -> str:
    n = 1
    while f"{prefix}-{n}" in used:
        n += 1
    return f"{prefix}-{n}"


def _narrative(version, nid, f) -> Narrative:
    for n in version.narratives:
        if n.id == nid:
            return n
    raise EditError(f"{f}.narrative_id", f"unknown narrative {nid}")


def _clause(narr: Narrative, cid, f) -> Clause:
    for c in narr.clauses:
        if c.id == cid:
            return c
    raise EditError(f"{f}.clause_id", f"unknown clause {cid}")


def _set_boundaries(project: Project, version, boundaries, f) -> None:
    """boundaries: sorted list of internal boundary offsets (rational strings).

    Phrases stay contiguous and keep their IDs and order; only spans move.
    """
    phrases = sorted(version.phrases, key=lambda p: parse_q(p.span.start))
    if not isinstance(boundaries, list) or len(boundaries) != len(phrases) - 1:
        raise EditError(f"{f}.boundaries", f"expected {len(phrases) - 1} internal boundaries")
    try:
        pts = [parse_q(b) for b in boundaries]
    except ValueError as e:
        raise EditError(f"{f}.boundaries", str(e))
    start, end = parse_q(phrases[0].span.start), parse_q(phrases[-1].span.end)
    full = [start] + pts + [end]
    if any(x >= y for x, y in zip(full, full[1:])):
        raise EditError(f"{f}.boundaries", "boundaries must be strictly increasing inside the passage")
    for p, a, b in zip(phrases, full, full[1:]):
        new_span = Span(start=_fmt(a), end=_fmt(b))
        if new_span.model_dump() != p.span.model_dump():
            p.span = new_span
            p.boundary_origin = "user_authored"
        p.label = span_label(project, a, b)


def _fmt(x) -> str:
    from .rational import format_q
    return format_q(x)


def _set_key(version, op, f, new_rev) -> None:
    key = next((c for c in version.contexts if c.kind == "key"), None)
    if key is None:
        raise EditError(f"{f}", "no key region to correct")
    if op.get("unknown"):
        value = None
    else:
        tonic, mode = op.get("tonic"), op.get("mode")
        try:
            theory.parse_spelled(tonic or "")
        except ValueError as e:
            raise EditError(f"{f}.tonic", str(e))
        if mode not in ("major", "minor"):
            raise EditError(f"{f}.mode", "mode must be major or minor")
        value = {"tonic": tonic, "mode": mode}
    if value == key.value:
        return
    key.history.append({"value": copy.deepcopy(key.value), "origin": key.origin, "replaced_at_revision": new_rev,
                        "by": "context_correction"})
    key.value = value
    key.origin = "user_supplied"
    key.review_status = "reviewed"
    key.supplied_by = "context correction in the workbench"


def _start_reading(project: Project, version, new_rev: int, title: str) -> None:
    """For a passage with no authored reading: one interpretation per phrase,
    citing the observations its structural-account sentence uses, and a
    reading whose clauses start as that computed sentence for George to rewrite."""
    from .models import Interpretation

    ana = analyze_version(project, version)
    by_obs = {o["id"]: o for o in ana["observations"]}
    existing = {i.phrase_id: i for i in version.interpretations}
    clauses = []
    prev = None
    for i, sc in enumerate(ana["structural_account"]["clauses"]):
        it = existing.get(sc["phrase_id"])
        if it is None:
            iid = _fresh_id({x.id for x in version.interpretations}, "my-gesture")
            it = Interpretation(id=iid, phrase_id=sc["phrase_id"], label="my_reading",
                                description="(your interpretation — edit the clause to say what this phrase does)",
                                observation_ids=sc["observation_ids"], origin="user_authored",
                                evidence_snapshot=snapshot_for(sc["observation_ids"], by_obs),
                                snapshot_revision=new_rev)
            version.interpretations.append(it)
        cid = f"c{i + 1}"
        clauses.append(Clause(id=cid, text=sc["text"], interpretation_ids=[it.id],
                              refers_back_to=[prev] if prev else [], origin="computed",
                              history=[ClauseRevision(text=sc["text"], origin="computed", revision=new_rev,
                                                      note="starting text from the structural account")]))
        prev = cid
    nid = _fresh_id({n.id for n in version.narratives}, "reading-user")
    version.narratives.append(Narrative(id=nid, title=title, mode="musical_metaphor", origin="user_authored",
                                        clauses=clauses))
    version.active_narrative_id = nid
