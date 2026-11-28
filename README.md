# John Williams Music Engine — workbench (M1 + M2 core)

[![CI](https://github.com/gngengwe/john-williams-music-engine/actions/workflows/ci.yml/badge.svg)](https://github.com/gngengwe/john-williams-music-engine/actions/workflows/ci.yml)

A musical-language workbench for hearing a passage as a **connected sequence of musical actions**.
You can follow one reading of how the melody unfolds, open the evidence behind each clause, change one
musical decision, and hear what changes.

It ships with two passages:
- a **synthetic eight-bar fixture** written for the project handoff. **It is not John Williams music.**
- the **Ode to Joy** theme (Beethoven, public domain), entered by hand with a simple harmonization added for this project.

You can import your own clean MusicXML passages. The Williams validation examples (Close Encounters, Raiders March,
Hedwig's Theme) are waiting on source files; see [docs/WILLIAMS_SOURCES.md](docs/WILLIAMS_SOURCES.md).
No model has been trained, no Williams analysis has been done, and the app does not claim to translate
music into English.

- **Hosted demo:** https://jwme-3ee.pages.dev (custom domain https://jwme.ngengwe.com once its DNS record is added). This is a static build: the engine computed the analysis ahead of time, and your edits are saved in your browser.
- **Full local workbench:** every feature, with edits saved as versioned JSON on disk.

## Run it locally (Windows, macOS, Linux)

Requirements: Python 3.11+, Node 20+.

```bash
# one-time setup
python -m venv .venv
.venv/Scripts/pip install -r requirements.txt      # macOS/Linux: .venv/bin/pip
cd web && npm install && npm run build && cd ..

# launch
.venv/Scripts/python -m engine serve               # → http://127.0.0.1:8765
```

On Windows you can run `./run.ps1` instead. It does the setup if needed and then launches.
Saved projects live in `data/projects/<id>/`. The folder holds `project.json` (the current
revision), `revisions/rNNNN.json` (one immutable snapshot per revision) and `history.jsonl`.

Without the browser:

```bash
.venv/Scripts/python -m engine import song.musicxml              # list parts
.venv/Scripts/python -m engine import song.musicxml --part 0 --title "My song" --composer "me"
.venv/Scripts/python -m engine analyze    # every computed observation + the structural account
.venv/Scripts/python -m engine compare    # final-chord A/B comparison
```

## What you can do

1. **Listen.** Play the melody and its simple block-chord accompaniment, or either one alone. Pause, resume, stop, loop the selected phrase, and switch between A and B mid-playback without losing your place.
2. **Read.** One connected paragraph (the authored demo reading) is shown, with each clause linked to a phrase. Click a clause to highlight and replay its phrase. A second mode shows a **structural account** that the engine assembles from computed observations by fixed templates.
3. **Ask “Why?”** Each phrase lists:
   - **What happens:** computed facts such as notes, scale degrees, chord positions, repeats, transpositions and ending context.
   - **Why this reading:** the authored interpretation and its relations to other phrases, alongside the rule-based proposal with its rule trace.
   - **One way to hear it:** the metaphor clause and its wording history.
4. **Compare and change.** Create version B, which replaces only the final chord (C → G7). The melody is checked to be identical. The bar-8 accompaniment really changes, chord-relative observations are recomputed, and the arrival interpretation is flagged *needs review*. An editable alternative wording is offered.
5. **Edit and save.** Edit clause wording, start your own reading, move phrase boundaries, correct or clear the declared key, and mark interpretations as reviewed. Every save is a new revision, and any earlier revision can be restored.
6. **Import (M2).** Import MusicXML with an explicit melody-part choice. Rests, ties, pickups and tuplets keep exact timing.
   - A key with no declared mode stays *unknown*, and key proposals are listed but not applied.
   - Chord symbols become chord regions with block-chord playback.
   - Each limitation found during import is listed in the passage's notes.
7. **Any harmony edit.** Pick any chord region and a replacement chord. The A/B comparison, constraint checks and review flags work on every passage.
8. **John Williams targets (M3 groundwork).** Ten Williams themes are catalogued with the questions each will test, and **no notes** are included.
   - **Import score…** brings in a score you obtained legitimately. It stays private: it is never committed or published.
   - **Build** creates public-domain comparison passages from music21's corpus.
   - **Passage profiles** compare every passage on defined measures.
   - See [docs/WILLIAMS_SOURCES.md](docs/WILLIAMS_SOURCES.md).
9. **Export.** Download the project JSON, or MusicXML of any version: melody, measures, key, meter, tempo and chord symbols. The round trip is tested.

## Tests and verification

```bash
.venv/Scripts/python -m pytest -q                    # 32 checks: invariants, A/B, staleness, transposition, import/export, API
cd web && npm run verify:browser                     # 53 checks (M1 loop) in headless Edge/Chrome against the real server
cd web && npm run verify:m2                          # 31 checks (picker, import, generic A/B, key proposals, readings, Williams catalog)
cd web && npm run build:static && npm run verify:static   # the hosted build
```

Browser checks cover scheduled audio triggers and offline-rendered sample buffers (A vs B). They cannot
*hear* the result, so a listening check by a person is still needed.

## Deploy (Cloudflare Pages)

```bash
cd web && npm run snapshot && npm run deploy   # snapshot → static build → wrangler pages deploy
```

CI (GitHub Actions) runs every suite on each push and fails if `web/public/snapshot.json` is stale.
The hosted demo covers only the synthetic passage; import and multi-passage work need the local engine.

## Layout

| Path | What it holds |
|---|---|
| `engine/` | Python core: models, theory, analysis, variations (harmony replace, transpose), edits, storage, API, CLI |
| `engine/importers/`, `engine/exporters.py` | MusicXML import (music21) and bounded MusicXML export |
| `fixtures/` | Synthetic fixture and its builder; `fixtures/musicxml/` holds Ode to Joy (and its example reading) plus the import-features test file |
| `web/` | React + TypeScript + Vite + Tone.js interface |
| `tests/` | pytest checks and browser verification scripts |
| `docs/` | Decisions, data contract, limitations, Williams sources, visual style |

Background: [JOHN_WILLIAMS_MUSIC_ENGINE_CLI_HANDOFF.md](JOHN_WILLIAMS_MUSIC_ENGINE_CLI_HANDOFF.md).
