"""Narrow local API (bind to 127.0.0.1 only).

Operations: load_project, analyze, save edits, apply_variation, export,
history, revert, reset. The browser addresses projects by ID + revision; it
never sends filesystem paths.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pathlib import Path

from pydantic import BaseModel, ValidationError

from . import ENGINE_VERSION
from .analysis import analyze_project
from .edits import EditError, apply_ops
from .storage import ROOT, ConflictError, ProjectStore
from .variations import VariationError, apply_replace_harmony

WEB_DIST = ROOT / "web" / "dist"


class EditBody(BaseModel):
    base_revision: int
    version_id: str
    ops: list[dict[str, Any]]


class VariationBody(BaseModel):
    base_revision: int
    source_version_id: str
    operation: str
    span_q: dict[str, str]
    replacement: dict[str, str]


class ImportBody(BaseModel):
    filename: str
    data_base64: str
    part_index: int | None = None
    project_id: str | None = None
    title: str | None = None
    composer_attribution: str = "unknown"
    provenance: str = ""
    source_kind: str = "lead_sheet"
    measure_from: int | None = None
    measure_to: int | None = None
    catalog_id: str = ""
    redistribution: str = "unknown"


class RevisionBody(BaseModel):
    base_revision: int
    to_revision: int | None = None


def _err(status: int, field: str, message: str) -> HTTPException:
    return HTTPException(status_code=status, detail={"field": field, "message": message})


def create_app(store: ProjectStore | None = None) -> FastAPI:
    store = store or ProjectStore()
    store.ensure_demo()
    store.ensure_examples()
    app = FastAPI(title="John Williams Music Engine (local)", version=ENGINE_VERSION)

    def payload(project_id: str) -> dict:
        try:
            p = store.load(project_id)
        except KeyError:
            raise _err(404, "project_id", f"unknown project {project_id}")
        result = analyze_project(p)
        return {
            "engine_version": ENGINE_VERSION,
            "project": p.model_dump(mode="json"),
            **result,
            "history": store.history(project_id)[-50:],
        }

    @app.get("/api/health")
    def health():
        return {"ok": True, "engine_version": ENGINE_VERSION, "data_dir": str(store.data_dir)}

    @app.get("/api/projects")
    def list_projects():
        return store.list()

    @app.get("/api/projects/{project_id}")
    def load_project(project_id: str):
        return payload(project_id)

    @app.post("/api/projects/{project_id}/edits")
    def save_edits(project_id: str, body: EditBody):
        try:
            p = store.load(project_id)
            if p.revision != body.base_revision:
                raise ConflictError(f"project is at revision {p.revision}, edit was based on {body.base_revision}")
            summaries = apply_ops(p, body.version_id, body.ops)
            if not summaries:
                return payload(project_id)
            store.commit(p, body.base_revision, "edit", f"[{body.version_id}] " + "; ".join(summaries))
        except KeyError as e:
            raise _err(404, "project_id", str(e))
        except ConflictError as e:
            raise _err(409, "base_revision", str(e))
        except EditError as e:
            raise _err(422, e.field, e.message)
        except ValidationError as e:
            raise _err(422, "project", e.errors()[0]["msg"] if e.errors() else str(e))
        return payload(project_id)

    @app.post("/api/projects/{project_id}/variations")
    def apply_variation(project_id: str, body: VariationBody):
        if body.operation != "replace_harmony":
            raise _err(422, "operation", "only replace_harmony is implemented")
        try:
            p = store.load(project_id)
            if p.revision != body.base_revision:
                raise ConflictError(f"project is at revision {p.revision}, edit was based on {body.base_revision}")
            new = apply_replace_harmony(p, body.source_version_id, body.span_q, body.replacement)
            p.versions.append(new)
            store.commit(p, body.base_revision, "variation",
                         f"replace_harmony {body.span_q} → {body.replacement.get('symbol')} as version {new.id}")
        except KeyError as e:
            raise _err(404, "id", str(e))
        except ConflictError as e:
            raise _err(409, "base_revision", str(e))
        except VariationError as e:
            raise _err(422, e.field, e.message)
        return payload(project_id)

    @app.post("/api/projects/{project_id}/revert")
    def revert(project_id: str, body: RevisionBody):
        try:
            store.revert(project_id, body.base_revision, int(body.to_revision))
        except (KeyError, TypeError) as e:
            raise _err(404, "to_revision", str(e))
        except ConflictError as e:
            raise _err(409, "base_revision", str(e))
        return payload(project_id)

    @app.post("/api/projects/{project_id}/reset")
    def reset(project_id: str, body: RevisionBody):
        try:
            store.reset_from_fixture(project_id, body.base_revision)
        except KeyError as e:
            raise _err(404, "project_id", str(e))
        except ConflictError as e:
            raise _err(409, "base_revision", str(e))
        return payload(project_id)

    @app.get("/api/catalog")
    def catalog():
        from .catalog import catalog_status
        return catalog_status(store)

    @app.get("/api/profiles")
    def passage_profiles():
        from .profiles import profiles
        return profiles([store.load(m["project_id"]) for m in store.list()])

    @app.post("/api/catalog/{target_id}/build")
    def build_target(target_id: str):
        from .catalog import build_comparison
        from .importers.musicxml import ImportError_
        try:
            p = build_comparison(store, target_id)
        except KeyError:
            raise _err(404, "target_id", f"{target_id} is not a buildable comparison target")
        except ImportError_ as e:
            raise _err(422, e.field, e.message)
        return payload(p.project_id)

    @app.post("/api/import")
    def import_source(body: ImportBody):
        """Without part_index: inspect and list parts. With it: create the project."""
        import base64
        import re as _re

        from .importers.musicxml import MAX_BYTES, ImportError_, import_musicxml, inspect_musicxml
        if len(body.data_base64) > MAX_BYTES * 4 // 3 + 16:
            raise _err(413, "file", "file too large")
        try:
            data = base64.b64decode(body.data_base64, validate=True)
        except Exception:
            raise _err(422, "data_base64", "not valid base64")
        name = Path(body.filename).name
        if not name.lower().endswith((".xml", ".musicxml", ".mxl")):
            raise _err(422, "filename", "expected a .musicxml, .xml or .mxl file")
        try:
            if body.part_index is None:
                return inspect_musicxml(data, name)
            pid = body.project_id or _re.sub(r"[^a-z0-9-]+", "-", Path(name).stem.lower()).strip("-")[:48] or "imported"
            base = pid
            n = 2
            while store.exists(pid):
                pid = f"{base}-{n}"
                n += 1
            mr = None
            if body.measure_from is not None or body.measure_to is not None:
                if body.measure_from is None or body.measure_to is None or body.measure_from > body.measure_to:
                    raise ImportError_("measure_range", "give both first and last measure numbers, first ≤ last")
                mr = (body.measure_from, body.measure_to)
            project = import_musicxml(data, name, body.part_index, pid, title=body.title,
                                      composer_attribution=body.composer_attribution,
                                      provenance=body.provenance or f"uploaded file {name}",
                                      source_kind=body.source_kind, measure_range=mr,
                                      catalog_id=body.catalog_id, redistribution=body.redistribution)
        except ImportError_ as e:
            raise _err(422, e.field, e.message)
        except ValidationError as e:
            raise _err(422, "project", str(e.errors()[0]["msg"]))
        store.create(project, summary=f"imported {name} part {body.part_index}")
        return payload(project.project_id)

    @app.get("/api/projects/{project_id}/export.musicxml")
    def export_xml(project_id: str, version: str = "A"):
        from .exporters import NOT_PRESERVED, export_musicxml
        try:
            p = store.load(project_id)
            v = p.version(version)
        except KeyError as e:
            raise _err(404, "id", str(e))
        return Response(export_musicxml(p, v), media_type="application/vnd.recordare.musicxml+xml", headers={
            "Content-Disposition": f'attachment; filename="{project_id}-{version}-r{p.revision}.musicxml"',
            "X-JWME-Not-Preserved": "; ".join(NOT_PRESERVED)})

    @app.get("/api/projects/{project_id}/export")
    def export(project_id: str):
        data = payload(project_id)
        body = json.dumps({"exported_by": f"jwme {ENGINE_VERSION}", **data}, indent=2, ensure_ascii=False)
        return Response(body, media_type="application/json", headers={
            "Content-Disposition": f'attachment; filename="{project_id}-r{data["project"]["revision"]}.json"'})

    if WEB_DIST.exists():
        app.mount("/assets", StaticFiles(directory=WEB_DIST / "assets"), name="assets")

        @app.get("/{path:path}", include_in_schema=False)
        def spa(path: str):
            if path == "api" or path.startswith("api/"):
                raise _err(404, "path", f"unknown API path /{path}")
            target = (WEB_DIST / path).resolve()
            if path and target.is_file() and WEB_DIST.resolve() in target.parents:
                return FileResponse(target)
            return FileResponse(WEB_DIST / "index.html")
    else:
        @app.get("/", include_in_schema=False)
        def no_build():
            return JSONResponse({"message": "Frontend not built. Run: cd web && npm install && npm run build"})

    return app
