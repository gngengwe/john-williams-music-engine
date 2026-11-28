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

## Done in the follow-up session (2026-11-27)
- Fixed template grammar and verb agreement. Minor-key leading tone (#7) is now handled correctly.
- Changing the selected phrase or the loop setting while paused no longer resumes the old request.
- `npm run snapshot` now works cross-platform, and CI (`.github/workflows/ci.yml`) checks snapshot freshness.
- The "not John Williams music" notice is now a prominent chip under the title. The always-pass checks were replaced.
- Added the §6.6 transposition-invariance tests (engine level).
- **M2 core:**
  - MusicXML import with an explicit part choice (pickup, rest, tie, tuplet, unknown key with proposals, mid-bar chords), plus a passage picker.
  - A second passage (Ode to Joy) with an example reading.
  - Harmony edits on any chord region, and "Start a reading" for passages without one.
  - Bounded MusicXML export with a tested round trip, and measure-map position labels.
- OpenArt is registered as a user-scope MCP server.

## Williams groundwork (2026-11-27, later session)
- Ten-target catalog (no notes), guided private import, and measure-range import.
- Comparison set built from the music21 corpus, and passage profiles.
- The publishability rule is enforced by tests and the snapshot.
- **Blocked on George:** legitimate source files for targets 1–3 (Close Encounters signal, Raiders paragraph, Hedwig's Theme).

## Still open (quick)
- Mechanical phrasing in the structural account (fixed templates).
- Transposition is not yet offered in the UI.

## Remaining M2
- Chord-label correction (context fix without an audio change); meter/tempo correction.
- Adding or removing phrases; multi-voice import; repeat expansion with a source map.
- A passage George chooses (his own song or a cleared excerpt), with his reading.
- The §2.2 "two plausible continuations" (anticipation mode) is not implemented yet.
