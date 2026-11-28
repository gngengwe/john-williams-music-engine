"""Versioned JSON persistence with atomic writes.

Layout (default data dir: ./data):
    data/projects/<project_id>/project.json          current revision
    data/projects/<project_id>/revisions/r0001.json  immutable snapshot per revision
    data/projects/<project_id>/history.jsonl         one line per revision

Writes go to a temp file in the same directory, are fsynced, then os.replace'd,
so an interrupted save never leaves a half-written project.json.
"""

from __future__ import annotations

import datetime as _dt
import json
import os
import re
import tempfile
from pathlib import Path

from .analysis import analyze_version, snapshot_for
from .models import Project

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DATA_DIR = ROOT / "data"
FIXTURES_DIR = ROOT / "fixtures"
ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,63}$")


class ConflictError(RuntimeError):
    pass


def _atomic_write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


def _dump(project: Project) -> str:
    return json.dumps(project.model_dump(mode="json"), indent=2, ensure_ascii=False) + "\n"


def now_iso() -> str:
    return _dt.datetime.now(_dt.timezone.utc).isoformat(timespec="seconds")


def instantiate_from_fixture(fixture_path: Path) -> Project:
    """Load a fixture and snapshot each authored interpretation against the
    evidence computed at load time (revision 0)."""
    project = Project.model_validate_json(fixture_path.read_text(encoding="utf-8"))
    for v in project.versions:
        by_obs = {o["id"]: o for o in analyze_version(project, v)["observations"]}
        missing = [(i.id, oid) for i in v.interpretations for oid in i.observation_ids if oid not in by_obs]
        if missing:
            raise ValueError(f"fixture interpretations cite observations the engine does not produce: {missing}")
        for it in v.interpretations:
            it.evidence_snapshot = snapshot_for(it.observation_ids, by_obs)
            it.snapshot_revision = project.revision
    return project


class ProjectStore:
    def __init__(self, data_dir: Path | str | None = None):
        self.data_dir = Path(data_dir or os.environ.get("JWME_DATA_DIR") or DEFAULT_DATA_DIR)
        self.projects_dir = self.data_dir / "projects"

    def _dir(self, project_id: str) -> Path:
        if not ID_RE.match(project_id):
            raise KeyError(project_id)
        return self.projects_dir / project_id

    def list(self) -> list[dict]:
        out = []
        if self.projects_dir.exists():
            for d in sorted(self.projects_dir.iterdir()):
                pj = d / "project.json"
                if pj.exists():
                    p = Project.model_validate_json(pj.read_text(encoding="utf-8"))
                    out.append({"project_id": p.project_id, "title": p.title, "revision": p.revision,
                                "publishable": bool(p.sources) and all(s.usage.get("redistribution") == "allowed"
                                                                       for s in p.sources),
                                "catalog_id": next((s.catalog_id for s in p.sources if s.catalog_id), "")})
        return out

    def exists(self, project_id: str) -> bool:
        return (self._dir(project_id) / "project.json").exists()

    def load(self, project_id: str) -> Project:
        pj = self._dir(project_id) / "project.json"
        if not pj.exists():
            raise KeyError(project_id)
        return Project.model_validate_json(pj.read_text(encoding="utf-8"))

    def load_revision(self, project_id: str, revision: int) -> Project:
        p = self._dir(project_id) / "revisions" / f"r{revision:04d}.json"
        if not p.exists():
            raise KeyError(f"{project_id}@{revision}")
        return Project.model_validate_json(p.read_text(encoding="utf-8"))

    def history(self, project_id: str) -> list[dict]:
        h = self._dir(project_id) / "history.jsonl"
        if not h.exists():
            return []
        return [json.loads(line) for line in h.read_text(encoding="utf-8").splitlines() if line.strip()]

    def _write(self, project: Project, kind: str, summary: str) -> None:
        d = self._dir(project.project_id)
        text = _dump(project)
        _atomic_write(d / "revisions" / f"r{project.revision:04d}.json", text)
        _atomic_write(d / "project.json", text)
        entry = {"revision": project.revision, "at": now_iso(), "kind": kind, "summary": summary}
        with open(d / "history.jsonl", "a", encoding="utf-8", newline="\n") as fh:
            fh.write(json.dumps(entry, ensure_ascii=False) + "\n")

    def create(self, project: Project, summary: str = "created from fixture") -> Project:
        if self.exists(project.project_id):
            raise ConflictError(f"{project.project_id} already exists")
        self._write(project, "create", summary)
        return project

    def commit(self, project: Project, base_revision: int, kind: str, summary: str) -> Project:
        """Save `project` (already mutated from base_revision) as base_revision + 1."""
        current = self.load(project.project_id)
        if current.revision != base_revision:
            raise ConflictError(f"project is at revision {current.revision}, edit was based on {base_revision}")
        project.revision = base_revision + 1
        Project.model_validate(project.model_dump())  # full re-validation before write
        self._write(project, kind, summary)
        return project

    ensure_examples = None  # assigned below

    def ensure_demo(self, fixture_name: str = "synthetic-demo-01.json") -> Project:
        fixture = instantiate_from_fixture(FIXTURES_DIR / fixture_name)
        if self.exists(fixture.project_id):
            return self.load(fixture.project_id)
        return self.create(fixture)

    def reset_from_fixture(self, project_id: str, base_revision: int,
                           fixture_name: str = "synthetic-demo-01.json") -> Project:
        ex = next((e for e in EXAMPLES if e["project_id"] == project_id), None)
        fresh = build_example(ex) if ex else instantiate_from_fixture(FIXTURES_DIR / fixture_name)
        if fresh.project_id != project_id:
            raise KeyError(project_id)
        return self.commit(fresh, base_revision, "reset", "reset to the bundled fixture (earlier revisions kept)")

    def revert(self, project_id: str, base_revision: int, to_revision: int) -> Project:
        old = self.load_revision(project_id, to_revision)
        return self.commit(old, base_revision, "revert", f"restored the content of revision {to_revision}")


# --------------------------------------------------------------------------
# Imported passages (M2)

EXAMPLES = [
    {"project_id": "ode-to-joy-8", "file": "musicxml/ode-to-joy-8.musicxml", "part_index": 0,
     "title": "Ode to Joy — theme, 8 bars", "composer_attribution": "Ludwig van Beethoven (public domain melody); "
     "harmonization added for this project", "source_kind": "manual_entry",
     "provenance": "fixtures/musicxml/ode-to-joy-8.musicxml (entered by hand for this project)",
     "annotations": "musicxml/ode-to-joy-8.annotations.json", "redistribution": "allowed",
     "redistribution_basis": "public-domain melody (1824); encoding and harmonization made for this project"},
]


def apply_annotations(project: Project, ann: dict) -> Project:
    """Attach authored interpretations + readings to an imported project and
    snapshot them against the evidence computed now."""
    from .models import Interpretation, Narrative

    v = project.version(ann.get("version_id", "A"))
    v.interpretations = [Interpretation.model_validate(i) for i in ann.get("interpretations", [])]
    narrs = []
    for n in ann.get("narratives", []):
        for c in n["clauses"]:
            c.setdefault("history", [{"text": c["text"], "origin": c["origin"], "revision": project.revision,
                                      "note": "initial authored reading"}])
        narrs.append(Narrative.model_validate(n))
    v.narratives = narrs
    v.active_narrative_id = ann.get("active_narrative_id") or (narrs[0].id if narrs else None)
    ana = analyze_version(project, v)
    if not ana["validation"]["ok"]:
        raise ValueError(f"annotations do not validate: {ana['validation']['errors']}")
    by_obs = {o["id"]: o for o in ana["observations"]}
    missing = [(i.id, o) for i in v.interpretations for o in i.observation_ids if o not in by_obs]
    if missing:
        raise ValueError(f"annotations cite observations the engine does not produce: {missing}")
    for it in v.interpretations:
        it.evidence_snapshot = snapshot_for(it.observation_ids, by_obs)
        it.snapshot_revision = project.revision
    return project


def build_example(example: dict) -> Project:
    from .importers.musicxml import import_musicxml

    path = FIXTURES_DIR / example["file"]
    project = import_musicxml(path.read_bytes(), path.name, example["part_index"], example["project_id"],
                              title=example["title"], composer_attribution=example["composer_attribution"],
                              provenance=example["provenance"], source_kind=example["source_kind"],
                              redistribution=example.get("redistribution", "unknown"))
    if example.get("redistribution_basis"):
        project.sources[0].usage["redistribution_basis"] = example["redistribution_basis"]
    if example.get("annotations"):
        apply_annotations(project, json.loads((FIXTURES_DIR / example["annotations"]).read_text(encoding="utf-8")))
    return project


def _ensure_examples(self) -> None:
    for ex in EXAMPLES:
        if not self.exists(ex["project_id"]):
            self.create(build_example(ex), summary=f"imported {ex['file']}")


ProjectStore.ensure_examples = _ensure_examples
