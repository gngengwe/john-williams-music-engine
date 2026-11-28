# Known limits, unverified behaviour, and evaluation notes (M1)

## What is authored and what is computed
- **Authored (handoff):** the paragraph, the four gesture labels and descriptions, the relations, and the alternative wording "We are nearly there, but I still have something to say." They are labelled `handoff_authored` everywhere. They are not automatically discovered findings.
- **Computed:** every observation tagged `computed`.
- **Rule-based candidates:** `heuristic_proposal` items, such as the phrase-ending rule and the non-chord-tone labels.
- **Engine finding the handoff did not list:** bar 6 = bar 2 transposed up 7 semitones. This is an exact relationship in the fixture, not a claim about Williams.

## Not verified
- **Audible quality.** No person has listened in this environment. The checks confirm the scheduled triggers, their timing grid, the absence of hanging voices, and that offline-rendered samples are identical for the melody and differ in bar 8. Whether the A/B difference is *perceptible and meaningful* needs a listening check by George.
- **Whether the reading feels connected and useful** (handoff §13.2 questions). This needs George's feedback.
- **Safari and Firefox** were not tested; only headless Edge (Chromium) was.
- **Long-running sessions and mobile layouts** were only lightly considered.

## Known limits
- MusicXML import covers one voice of one chosen part. MIDI import is not implemented.
- Repeats are not expanded, grace notes are skipped, and only the first key is used.
- Imported accompaniment uses default close voicings of the chord symbols. It is not the source's accompaniment.
- Adding or removing phrases is not supported; only boundaries between existing phrases can move.
- The hosted demo covers the synthetic passage only.
- Notes that cross a barline are grouped with the bar of their onset in bar comparisons. The fixture has none.
- Only the key can be corrected as context. Chord-label correction without an audio change, and meter or tempo changes, are not implemented.
- The ending rules are crude: five boolean conditions. They are a teaching aid with a visible trace, not a cadence detector.
- The structural account uses fixed templates and can read mechanically.
- The hosted demo cannot re-segment phrases or correct the key, because those need the Python engine. Its edits live in one browser's localStorage.
- Synth playback is a rendering of the supplied events, not an orchestration or a recording.
- Transposition invariance (§6.6) is tested at engine level (four intervals). Transposition is not yet exposed in the UI.
- The accompaniment timbre changed to triangle for small speakers. This is still **not confirmed by ear**.
