# John Williams Music Engine — workbench (M1)

A musical-language workbench for hearing a passage as a **connected sequence of musical actions**.
You can follow one reading of how the melody unfolds, open the evidence behind each clause, change one
musical decision, and hear what changes.

This first version runs on a **synthetic eight-bar fixture** that was written for the project handoff.
**It is not John Williams music.** The Williams validation examples (Close Encounters, Raiders March,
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
.venv/Scripts/python -m engine analyze    # every computed observation + the structural account
.venv/Scripts/python -m engine compare    # final-chord A/B comparison
```

## What you can do (M1)

1. **Listen.** Play the melody and its simple block-chord accompaniment, or either one alone. Pause, resume, stop, loop the selected phrase, and switch between A and B mid-playback without losing your place.
2. **Read.** One connected paragraph (the authored demo reading) is shown, with each clause linked to a phrase. Click a clause to highlight and replay its phrase. A second mode shows a **structural account** that the engine assembles from computed observations by fixed templates.
3. **Ask “Why?”** Each phrase lists:
   - **What happens:** computed facts such as notes, scale degrees, chord positions, repeats, transpositions and ending context.
   - **Why this reading:** the authored interpretation and its relations to other phrases, alongside the rule-based proposal with its rule trace.
   - **One way to hear it:** the metaphor clause and its wording history.
4. **Compare and change.** Create version B, which replaces only the final chord (C → G7). The melody is checked to be identical. The bar-8 accompaniment really changes, chord-relative observations are recomputed, and the arrival interpretation is flagged *needs review*. An editable alternative wording is offered.
5. **Edit and save.** Edit clause wording, start your own reading, move phrase boundaries, correct or clear the declared key, and mark interpretations as reviewed. Every save is a new revision, and any earlier revision can be restored.

## Tests and verification

```bash
.venv/Scripts/python -m pytest -q tests              # musical invariants, A/B, dependencies, persistence, API
cd web && npm run verify:browser                     # 53 checks in headless Edge/Chrome against the real server
cd web && npm run build:static && npm run verify:static   # the hosted build
```

Browser checks cover scheduled audio triggers and offline-rendered sample buffers (A vs B). They cannot
*hear* the result, so a listening check by a person is still needed.

## Deploy (Cloudflare Pages)

```bash
cd web && npm run snapshot && npm run deploy   # snapshot → static build → wrangler pages deploy
```

## Layout

| Path | What it holds |
|---|---|
| `engine/` | Python core: models, theory, analysis, variations, edits, storage, API, CLI |
| `fixtures/` | Synthetic fixture JSON and its builder |
| `web/` | React + TypeScript + Vite + Tone.js interface |
| `tests/` | pytest checks and browser verification scripts |
| `docs/` | Decisions, data contract, limitations, Williams sources, visual style |

Background: [JOHN_WILLIAMS_MUSIC_ENGINE_CLI_HANDOFF.md](JOHN_WILLIAMS_MUSIC_ENGINE_CLI_HANDOFF.md).
