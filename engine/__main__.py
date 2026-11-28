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
    sn = sub.add_parser("snapshot", help="write the precomputed payloads used by the static (Cloudflare Pages) build")
    sn.add_argument("--out", default="web/public/snapshot.json")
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

    project = instantiate_from_fixture(FIXTURES_DIR / "synthetic-demo-01.json")
    if args.cmd == "snapshot":
        from pathlib import Path
        from .snapshot import build_snapshot

        out = Path(args.out)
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
