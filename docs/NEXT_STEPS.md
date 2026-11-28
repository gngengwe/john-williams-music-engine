# Next steps (after M1) — from an independent Fable review, 2026-11-27

**Recommended next milestone:** close M1 properly with a human listening review, then build M2 on one
non-Williams MusicXML passage. Do not start M3 until the workflow has survived a second, imported passage.

## George
1. **Listening review (30–45 min; this is the real M1 gate).** Run the workbench locally. Use headphones *and* laptop speakers. Answer the five questions in handoff §13.2 (continuity, grounding, specificity, learning value, control) and save the notes here in `docs/`. Check especially that the bar-8 C → G7 change is clearly audible.
2. **DNS:** add `CNAME jwme → jwme-3ee.pages.dev` (proxied) in the ngengwe.com zone.
3. **Auto-deploy:** choose between a GitHub Action running `wrangler pages deploy` (needs a `CLOUDFLARE_API_TOKEN` repo secret) and a new Git-connected Pages project (root `web`, build `npm ci && npm run build:static`, output `dist-static`). Direct-upload projects reportedly cannot be converted to Git integration; this was not checked.
4. **Sources for M2/M3:** one clean non-Williams MusicXML passage, plus any Williams source you legitimately hold (the smallest first, e.g. the Close Encounters signal). Record provenance as in `WILLIAMS_SOURCES.md`.
5. **OpenArt images** from the prompts in `VISUAL_STYLE.md`. This is cosmetic, so do it last.

## Done right after the review
- The accompaniment timbre changed from sine to triangle so the low chords survive small speakers. **Not yet confirmed by ear.**
- The hosted demo now warns when this browser's saved edits predate a new demo build.
- The always-pass browser check was replaced with a real assertion.

## Still open (quick)
- Template grammar slips ("Bars 3–4 matches…") and mechanical phrasing in the structural account.
- Changing the loop toggle or selected phrase while paused resumes the old request.
- `npm run snapshot` assumes the Windows venv path.
- No CI yet. Add pytest, a typecheck, and a snapshot-freshness check.
- Make the "synthetic fixture — not John Williams music" notice more prominent.

## M2
- Remove fixture literals from the UI (project ID, the 28–32 span, G7, phrase-4, the 4/4 position label).
- MusicXML import (music21): part selection, rests, ties, pickups, tuplets, and a measure-map-aware position label.
- Chord-label correction. Fix minor-key handling (harmonic-minor leading tone, Roman numerals) or label minor support as limited.
- Transposition-invariance test (§6.6).
- A second passage with an authored reading, plus export.
- The §2.2 "two plausible continuations" (anticipation mode) is not implemented yet.
