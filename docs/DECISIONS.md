# Decisions (reversible unless noted)

| # | Decision | Why | How to reverse |
|---|---|---|---|
| D1 | Stack: Python core (Pydantic + FastAPI) + React/TS/Vite + Tone.js | The repo was empty; this is the handoff default, and Python 3.11 + Node 26 are both available | — |
| D2 | **music21 deferred to M2** | The fixture's facts (intervals, transposition, chord membership, scale degree) are exact arithmetic over spelled pitches. music21 adds weight but no accuracy here; it is needed for MusicXML import | Add to requirements when the importer lands |
| D3 | Observations are **never stored**; they are recomputed from events + context on every load | They cannot drift from the music, and edits recompute directly (§10.6) | Cache keyed by revision + method version if needed later |
| D4 | Dependency tracking by **evidence fingerprints**. Each interpretation stores a hash of each cited observation's inputs, taken when it was authored or last reviewed; a mismatch means *needs review* | Precise and explainable staleness. A prose edit never touches the music, and a chord edit flags exactly the interpretations whose evidence moved | — |
| D5 | Musical variants are **versions inside one project** (A, B, …), each with its own annotations copied from its parent | Lets B's reading be revised without touching A's; the A/B comparison is between two concrete event sets | — |
| D6 | **Every edit is saved immediately as a new revision** (autosave), not a separate draft and commit | Simplest robust save/reload, with a full history and Restore | A draft layer can sit above it |
| D7 | Atomic writes (temp file + fsync + `os.replace`) and optimistic concurrency (`base_revision`, HTTP 409) | Interrupted saves cannot corrupt the project; stale tabs cannot overwrite | — |
| D8 | Accompaniment velocity uses an equal-power normalisation, `0.32·√(3/n)` | 3-, 4- and 5-voice chords sound similar in loudness (§6.1). This is a rendering choice, not a laboratory stimulus | Change in the fixture builder |
| D9 | Phrase-ending proposals and non-chord-tone labels are **rule-based candidates** (`heuristic_proposal`) with visible rule traces | §3.4: no invented confidence percentages | — |
| D10 | The structural account is **template text from observations** | It updates automatically when the music changes (A vs B), while the authored metaphor is flagged rather than rewritten | Replace with an optional, validated LLM adapter later (§12.3) |
| D11 | Phrase boundaries snap to melody note onsets; phrases stay contiguous and keep their IDs | Keeps interpretation→phrase links stable | Allow gaps when needed |
| D12 | Context correction implemented for **key** only (including "unknown") | Exercises the context-vs-variant distinction; chord *label* correction without an audio change is next | — |
| D13 | Playback: every play/seek/resume/A-B switch clears the transport and schedules a fresh, clipped event list. Notes sustained at the start offset are triggered directly on the audio clock | Prevents double scheduling and hanging notes. Tone can skip a timeline event placed exactly at a non-zero start offset (found by the browser checks) | — |
| D14 | Hosted version is a **static snapshot** on Cloudflare Pages (chosen by George). The engine precomputes A and A+B; the page stores wording edits, readings and reviews in localStorage; re-segmentation and key correction are local-only | Pages serves static files; the engine stays Python | Pyodide (engine in the browser) or a Python Worker later |
| D15 | Subdomain `jwme.ngengwe.com`; public GitHub repo including the handoff (chosen by George) | — | — |
| D16 | Visual identity "Score & Light" is built in code (SVG/CSS). OpenArt image slots are documented but empty | No OpenArt connection was available to the agent | Generate the images from docs/VISUAL_STYLE.md and drop them in |
| D17 | Solfège is shown only as movable-do in major keys, labelled as such | §15: do not assume a minor or chromatic syllable system | Add a configurable convention |
