"""Precomputed payloads for the static (Cloudflare Pages) build.

The hosted page has no Python engine, so the engine computes everything here
ahead of time: the original project (A) and the project after the documented
replace_harmony variation (A + B). The static page only does bookkeeping on
top (wording edits, readings, review marks) and keeps them in the visitor's
browser. Edits that need re-analysis (phrase boundaries, key correction) are
local-engine only.
"""

from __future__ import annotations

import copy

from . import ENGINE_VERSION
from .analysis import analyze_project
from .storage import FIXTURES_DIR, instantiate_from_fixture, now_iso
from .variations import apply_replace_harmony


def _payload(project, history) -> dict:
    return {"engine_version": ENGINE_VERSION, "project": project.model_dump(mode="json"),
            **analyze_project(project), "history": history}


def build_snapshot() -> dict:
    from .catalog import assert_publishable

    base = instantiate_from_fixture(FIXTURES_DIR / "synthetic-demo-01.json")
    assert_publishable(base)  # the hosted site may only carry redistributable sources
    h0 = [{"revision": 0, "at": "fixture", "kind": "create", "summary": "created from fixture"}]
    with_b = copy.deepcopy(base)
    with_b.versions.append(apply_replace_harmony(with_b, "A", {"start": "28", "end": "32"}, {"symbol": "G7"}))
    with_b.revision = 1
    h1 = h0 + [{"revision": 1, "at": "precomputed", "kind": "variation",
                "summary": "replace_harmony {'start': '28', 'end': '32'} → G7 as version B"}]
    return {
        "kind": "jwme-static-snapshot",
        "engine_version": ENGINE_VERSION,
        "generated_at": now_iso(),
        "note": "Computed by `python -m engine snapshot`. Regenerate after changing the engine or fixture.",
        "initial": _payload(base, h0),
        "with_b": _payload(with_b, h1),
    }
