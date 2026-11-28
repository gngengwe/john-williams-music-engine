"""Command line:

    python -m engine serve   [--port 8765] [--data-dir data]
    python -m engine analyze [--version A] [--json]
    python -m engine compare            # builds version B in memory (not saved)
"""

from __future__ import annotations

import argparse
import json
import sys

from .analysis import analyze_version, compare_versions
from .storage import FIXTURES_DIR, ProjectStore, instantiate_from_fixture
from .variations import apply_replace_harmony


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m engine")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("serve")
    s.add_argument("--port", type=int, default=8765)
    s.add_argument("--data-dir", default=None)
    a = sub.add_parser("analyze")
    a.add_argument("--version", default="A")
    a.add_argument("--json", action="store_true")
    sub.add_parser("compare")
    im = sub.add_parser("import", help="import a MusicXML passage as a new project")
    im.add_argument("file")
    im.add_argument("--part", type=int, default=None, help="melody part index (omit to list parts)")
    im.add_argument("--id", default=None)
    im.add_argument("--title", default=None)
    im.add_argument("--composer", default="unknown")
    im.add_argument("--provenance", default="")
    im.add_argument("--annotations", default=None, help="optional authored annotations JSON")
    im.add_argument("--measures", default=None, help="measure range, e.g. 9-16")
    im.add_argument("--catalog", default="", help="catalog target id, e.g. jw-raiders-march")
    im.add_argument("--redistribution", default="unknown", choices=["unknown", "not_allowed", "allowed"],
                    help="may this source be committed/published? Williams scores: not_allowed")
    ca = sub.add_parser("catalog", help="list Williams targets and comparison passages with their status")
    ca.add_argument("--data-dir", default=None)
    bc = sub.add_parser("build-comparison", help="build comparison passages from the music21 corpus")
    bc.add_argument("target", nargs="?", default="all")
    bc.add_argument("--data-dir", default=None)
    im.add_argument("--data-dir", default=None)
    sn = sub.add_parser("snapshot", help="write the precomputed payloads used by the static (Cloudflare Pages) build")
    sn.add_argument("--out", default="web/public/snapshot.json")
    sn.add_argument("--check", action="store_true", help="exit 1 if the committed snapshot is stale")
    args = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")  # Windows consoles default to cp1252

    if args.cmd == "serve":
        import uvicorn
        from .api import create_app

        app = create_app(ProjectStore(args.data_dir))
        print(f"John Williams Music Engine → http://127.0.0.1:{args.port}", flush=True)
        uvicorn.run(app, host="127.0.0.1", port=args.port, log_level="warning")
        return 0

    if args.cmd == "import":
        from pathlib import Path
        from .importers.musicxml import import_musicxml, inspect_musicxml
        from .storage import apply_annotations

        path = Path(args.file)
        data = path.read_bytes()
        if args.part is None:
            info = inspect_musicxml(data, path.name)
            print(f"{info['title']}: choose the melody part with --part N")
            for p in info["parts"]:
                print(f"  [{p['index']}] {p['name']}: {p['note_count']} notes, {p['measures']} measures, "
                      f"voices {','.join(p['voices'])}{', chord symbols' if p['has_chord_symbols'] else ''}")
            return 0
        pid = args.id or path.stem.lower().replace(" ", "-")
        mr = tuple(int(x) for x in args.measures.split("-", 1)) if args.measures else None
        project = import_musicxml(data, path.name, args.part, pid, title=args.title,
                                  composer_attribution=args.composer, provenance=args.provenance,
                                  measure_range=mr, catalog_id=args.catalog, redistribution=args.redistribution)
        if args.annotations:
            apply_annotations(project, json.loads(Path(args.annotations).read_text(encoding="utf-8")))
        ProjectStore(args.data_dir).create(project, summary=f"imported {path.name}")
        print(f"created project {pid}: " + "; ".join(project.notes))
        return 0

    if args.cmd in ("catalog", "build-comparison"):
        from .catalog import build_comparison, catalog_status, load_catalog

        store = ProjectStore(args.data_dir)
        if args.cmd == "build-comparison":
            ids = [t["id"] for t in load_catalog()["comparison"]] if args.target == "all" else [args.target]
            for tid in ids:
                p = build_comparison(store, tid)
                print(f"{tid}: {p.title} — {len([e for e in p.versions[0].events if e.part_id == 'melody'])} melody events")
            return 0
        cat = catalog_status(store)
        print("John Williams validation targets (sources must be supplied; stay private):")
        for t in sorted(cat["williams"], key=lambda x: x["priority"]):
            st = ", ".join(x["project_id"] for x in t["projects"]) or "source needed"
            print(f"  {t['priority']:>2}. {t['title']} — {t['work']} ({t['year']}): {st}")
        print("Comparison passages (public-domain compositions, music21 corpus):")
        for t in cat["comparison"]:
            print(f"  - {t['title']} — {t['composer']}: {t['status']}")
        return 0

    project = instantiate_from_fixture(FIXTURES_DIR / "synthetic-demo-01.json")
    if args.cmd == "snapshot":
        from pathlib import Path
        from .snapshot import build_snapshot

        out = Path(args.out)
        if args.check:
            fresh = build_snapshot()
            old = json.loads(out.read_text(encoding="utf-8"))
            for d in (fresh, old):
                d.pop("generated_at", None)
            if fresh != old:
                print(f"{out} is stale: run `python -m engine snapshot` and commit it")
                return 1
            print(f"{out} is up to date")
            return 0
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(build_snapshot(), ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
        print(f"wrote {out}")
        return 0
    if args.cmd == "analyze":
        ana = analyze_version(project, project.version(args.version))
        if args.json:
            json.dump(ana, sys.stdout, indent=2, ensure_ascii=False)
            return 0
        for o in ana["observations"]:
            tag = "" if o["origin"] == "computed" else f" [{o['origin']}]"
            print(f"{o['id']}: {o['summary']}{tag}")
        print("\nStructural account (template from computed observations):")
        for c in ana["structural_account"]["clauses"]:
            print("  " + c["text"])
        return 0

    if args.cmd == "compare":
        b = apply_replace_harmony(project, "A", {"start": "28", "end": "32"}, {"symbol": "G7"})
        project.versions.append(b)
        cmp_ = compare_versions(project, project.version("A"), b)
        print(json.dumps({k: cmp_[k] for k in ("melody_identical", "accompaniment_removed", "accompaniment_added",
                                               "observations_changed", "interpretations_needing_review_in_b",
                                               "ending_table")}, indent=2, ensure_ascii=False))
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
