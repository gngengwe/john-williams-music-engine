"""Williams validation targets (M3) and the public-domain comparison set.

The catalog holds titles and questions only, never notes. Williams scores are
supplied by George and stay private: a project is *publishable* only when
every source says `usage.redistribution == "allowed"`. The hosted snapshot
and the committed fixtures are checked against that rule.
"""

from __future__ import annotations

import json

from .models import Project
from .storage import FIXTURES_DIR, ProjectStore

CATALOG_PATH = FIXTURES_DIR / "catalog.json"


class NotPublishable(RuntimeError):
    pass


def load_catalog() -> dict:
    return json.loads(CATALOG_PATH.read_text(encoding="utf-8"))


def is_publishable(project: Project) -> bool:
    return bool(project.sources) and all(s.usage.get("redistribution") == "allowed" for s in project.sources)


def assert_publishable(project: Project) -> None:
    if not is_publishable(project):
        bad = [f"{s.id} ({s.usage.get('redistribution', 'unknown')})" for s in project.sources
               if s.usage.get("redistribution") != "allowed"]
        raise NotPublishable(f"{project.project_id} has sources that may not be redistributed: {', '.join(bad)}")


def catalog_status(store: ProjectStore) -> dict:
    cat = load_catalog()
    linked: dict[str, list[dict]] = {}
    for meta in store.list():
        p = store.load(meta["project_id"])
        for s in p.sources:
            if s.catalog_id:
                linked.setdefault(s.catalog_id, []).append(
                    {"project_id": p.project_id, "title": p.title, "publishable": is_publishable(p)})
    for group in ("williams", "comparison"):
        for t in cat[group]:
            t["projects"] = linked.get(t["id"], [])
            t["status"] = "imported" if t["projects"] else ("source_needed" if group == "williams" else "not_built")
    return cat


def build_comparison(store: ProjectStore, target_id: str) -> Project:
    from .importers.musicxml import import_corpus

    t = next((x for x in load_catalog()["comparison"] if x["id"] == target_id), None)
    if t is None:
        raise KeyError(target_id)
    if store.exists(t["id"]):
        return store.load(t["id"])
    project = import_corpus(
        t["corpus_path"], t["part_index"], t["id"], measure_range=tuple(t["measures"]) if t.get("measures") else None,
        title=t["title"], composer_attribution=f"{t['composer']}; public-domain composition",
        provenance=f"music21 bundled corpus: {t['corpus_path']} (encoding licence per music21 corpus/license.txt)",
        source_kind="other", catalog_id=t["id"],
        # The composition is public domain, but the encoding's licence is the
        # music21 corpus's: keep it private (local only) unless cleared.
        redistribution="unknown",
    )
    project.notes.insert(0, f"Comparison material (controls for: {t['controls_for']}). Not John Williams music.")
    store.create(project, summary=f"built comparison passage from {t['corpus_path']}")
    return project
