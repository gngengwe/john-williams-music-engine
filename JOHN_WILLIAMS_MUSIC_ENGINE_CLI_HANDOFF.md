# John Williams Music Engine — CLI AI Transfer Context

**Prepared for:** George Ngengwe  
**Prepared:** November 27, 2026, America/Los_Angeles  
**Document version:** 1.0  
**Purpose:** Give a CLI coding agent enough historical, conceptual, musical, and implementation context to build a useful first version without George having to reconstruct the project.  
**Status:** Build specification and transfer context. No application, trained model, Williams corpus, or completed Williams analysis is delivered by this document.

## Read this first

Build a musical-language workbench that helps George hear a passage as a **connected sequence of musical actions**: something begins, develops, repeats, changes, reaches, hesitates, returns, or settles. Connect that interpretation to the actual melody, harmony, rhythm, and phrase relationships. Let him listen, inspect the evidence, correct the interpretation, change a musical decision, and hear the difference.

Preserve two ambitions together:

- **v1 supplies the research destination:** a formal representation of musical grammar, eventually supporting music → symbols and symbolic instructions → music, with John Williams as the initial composer of interest.
- **v2 supplies the first product experience:** a coherent, inspectable account of what the flow of a melody could be saying, useful for learning, anticipation, and songwriting.

The first success is a musical passage that George hears and understands differently because of the tool. The code, representation, and later research should serve that experience.

### Instructions to the receiving CLI agent

1. Read this document and the actual repository instructions. Inspect the current project directory before choosing a structure. Reuse working code and dependencies when appropriate.
2. Treat the historical requirements in Section 1 as user context. Treat the technical defaults and examples elsewhere as recommendations made for this handoff, unless explicitly identified otherwise.
3. Build the first complete local demonstration in Section 8. Continue through playback, evidence links, a musical comparison, and save/reload. A scaffold or implementation plan alone is not the first deliverable.
4. Use the synthetic fixture in Section 6 immediately. Add the Williams examples when suitable source material is available. Missing Williams files should not prevent a working demonstration.
5. Keep computed musical facts, analytical judgments, and creative metaphor separately represented and editable.
6. Preserve v1's reverse direction through a documented variation/realization interface. Build a controlled musical edit first; expand into generation after the interpretation loop works.
7. Make ordinary reversible implementation decisions and document them. Ask George only when a consequential ambiguity cannot be resolved from this context or the repository.
8. Report what actually runs, how to launch it, what was verified, and the next unresolved decision. Do not describe authored demo annotations as automatically discovered findings.

## Contents

1. Historical context and decision status
2. Product definition and user experience
3. Meaning, grammar, and evidence
4. Williams proof-of-concept sequence and source handling
5. Functional scope and priorities
6. Fully specified synthetic demonstration
7. Proposed musical language and bidirectionality
8. Build milestones and first-session execution
9. Default technical architecture
10. Canonical data and annotation contracts
11. Analysis and import behavior
12. Playback, editing, and optional language models
13. Acceptance criteria and evaluation
14. Research roadmap
15. Open decisions and working defaults
16. Transfer checklist and launch prompt
17. Source ledger and technical references

---

## 1. Historical context and decision status

### 1.1 What was available for this handoff

The handoff uses the v1 and v2 conversation excerpts supplied in the project context, plus retrieved summaries/excerpts of the important assistant follow-ups. It does **not** claim access to complete verbatim transcripts of both conversations. In particular, the visible v1 research prompt is truncated after the beginning of its literature-review section. No project source files, score files, repository URL, or existing implementation were attached to this request.

The distinction matters: a past assistant suggestion is evidence of a proposed direction, not proof George approved a framework, dataset, or architecture. Source IDs C1–C5 in Section 17 document the available history and relevant background.

### 1.2 v1: the formal-language research vision

In **John Williams Music Engine v1**, dated March 4, 2026 in the available project history, George proposed an interdisciplinary investigation spanning music theory, computer science, linguistics, and law. The intended research materials could support a doctoral proposal, statement of purpose, and broader research agenda. [C1]

The core concept was to:

- Train machine-learning models on John Williams's orchestral scores.
- Analyze John Williams's orchestral scores.
- Identify recurring motifs, harmonic progressions, orchestration patterns, and rhythmic signatures.
- Represent those structures using symbolic tokens and a grammar-like system.
- Translate musical material into that representation.
- Generate musical material from symbolic instructions.
- Investigate whether a composer's stylistic grammar can be represented computationally as a language.

George then asked, **“Can this be prototyped.”**

Training was part of the original ambition. Deferring it until the representation, listening experience, and source corpus justify it is a new implementation recommendation, not a revision of that historical goal.

The retrieved assistant follow-up proposed an analysis-first pipeline: MIDI/MusicXML, segmentation, feature extraction, motif clustering, and tokens; then rule-based or retrieval-based generation of short passages, with a small Transformer as an optional later stage. Example proposed tokens included `MOTIF_A`, `HARM:CHROM_MEDIANT`, `RHY:OSTINATO_8TH`, `TEXTURE:FULL_ORCH`, and `FORM:BUILD→CADENCE`. These are historical assistant proposals, not an accepted schema. The record does not show a final choice among the proposed prototype directions or programming languages. [C2]

### 1.3 v2: what the musical flow could be saying

In **John Williams Music Engine v2**, beginning November 13, 2026, George was looking at a melody from *Come Fly with Me*. His initial interest was recognizing melodic patterns, their relationship to chords, hidden insights, and things that help him learn, anticipate, and write songs. [C3]

He clarified the request:

> “I was thinking more of a make shift language, like what if the flow of the melody said something, what would it mean”

After responding positively to the idea, he asked for another attempt:

> “Try is again, it seems like just half finished ideas instead of a.more connected sequence, but I like it already”

This correction is a central product requirement. The output needs continuity: each gesture or sentence develops what came before. A collection of disconnected descriptions will not satisfy the project.

The retrieved assistant follow-up included this connected interpretive example:

> “Give me your hand. We’ll take it nice and slow. Don’t know the steps? You don’t have to yet. Just move with me. There—like that. Now you’re dancing. That slip? We’ll call it style.”

Preserve that passage as an example of the **desired quality of continuity and imagined voice**. It is not a verified, measure-aligned analysis of *Come Fly with Me*, a lyric transcription, or a fixed translation of particular notes. The original score image is not available as a usable source in this handoff. [C4]

George then suggested John Williams's works as a fun proof of concept and asked whether to proceed in chat or with a CLI AI. The retrieved assistant recommendation was to establish two or three convincing examples first, then use a CLI for media organization, timestamping, looping, notation/speech alignment, alternative readings, and a prototype. Proposed examples were the *Close Encounters* five-note signal, a complete *Raiders March* paragraph, and *Hedwig’s Theme*. [C3, C4]

There is no evidence in the available record that those analyses were completed. The current request moves the work toward a CLI handoff. Carry the earlier conceptual validation forward as an **early build milestone**, rather than requiring George to return to chat before implementation can begin.

### 1.4 Relevant background about George

George has a computer-science background, prior programming experience, a filmmaking background, and an IP-law practice. He is learning piano and voice and has used a separate Song Map project to connect melody, chords, and solfège. These details explain why a system connecting intuition, formal relationships, audible examples, and narrative meaning fits his goals. They are not requirements to build an academic platform, legal workflow, or film database. [C1, C3, C5]

Design for a musically curious learner who can engage with technical detail when it helps. Show note names, chord relationships, and optionally scale degrees/solfège, while keeping the default experience focused on listening and understanding. Do not assume access to Song Map code, schemas, or files, and do not merge the projects automatically.

### 1.5 Decision ledger

| Item | Status | How the CLI agent should treat it |
|---|---|---|
| Project name: John Williams Music Engine | Established | Retain the name. |
| Music as a possible formal language | Explicit v1 intent | Preserve as the research direction. |
| Music → symbols and symbols → music | Explicit v1 intent | Design a forward representation and a bounded reverse path. |
| Melody relative to harmony; learning and anticipation | Explicit v2 intent | Make this useful in the first experience. |
| Connected interpretive sequence | Explicit v2 correction | Essential quality criterion. |
| John Williams as proof of concept | Explicit v2 interest | Preserve as the first named evaluation focus. |
| Close Encounters → Raiders → Hedwig | Earlier assistant proposal | Recommended evaluation order; not a confirmed corpus. |
| Validate examples before expanding implementation | Earlier assistant proposal | An early quality gate inside the build. |
| Python/TypeScript stack, local browser UI, data schema | New handoff recommendations | Use unless the actual repository or George provides a better constraint. |
| Trained model, licensed corpus, chosen editions | Not established | Do not claim they exist. |
| Existing functioning prototype | Not established | Inspect the repository; otherwise start a new local implementation. |

## 2. Product definition and user experience

### 2.1 Working product statement

**A workbench for listening to music as structured, developing expression: it exposes the musical evidence, proposes a coherent reading of the passage, and lets the user explore how changing the structure changes the experience.**

The primary object is a musical passage with its sources, notes, harmonic context, phrase relationships, interpretations, and revisions. A passage may have multiple valid readings. John Williams is the first composer focus; the data model should also accommodate George's own melodies and other appropriately sourced music.

### 2.2 The central interaction

George opens a passage, presses Play, and sees the melody progress over its chords. A paragraph expresses one possible connected reading. Selecting a clause highlights and replays the relevant phrase. Opening “Why?” reveals the concrete relationships behind the reading. He changes an ending or the supporting harmony, listens to A/B versions, and sees what that edit changes in the analysis. He can revise the prose and save his own reading.

The tool should answer several related questions:

- What is the melody doing at this moment?
- How does that behavior relate to the chord beneath it and the key around it?
- What earlier material does this phrase repeat, answer, extend, or transform?
- Why might this point feel like an arrival, interruption, or continuation?
- What are two plausible ways the passage could continue?
- Which musical change would make one of those possibilities more apparent?

### 2.3 Three useful modes

| Mode | User goal | First implementation |
|---|---|---|
| **Listen and understand** | Notice relationships while hearing them | Playback, phrase timeline, connected interpretation, evidence links. |
| **Compare and change** | Learn why a musical choice matters | A/B playback with one explicit edit and an explanation of its consequences. |
| **Anticipate and compose** | Predict plausible movement and create with intention | Initially a guided exercise; later prefix-only continuation suggestions and constrained realization. |

Use a small number of clear controls. Keep the evidence detail expandable. A meaningful twenty-second example is more valuable at the beginning than a dashboard full of analytics.

### 2.4 Desired interface

The main view should include a title/source line, playback controls, a phrase timeline, and one readable connected paragraph. Selecting a phrase reveals melody notes, chord labels, scale degrees where supported, and its relationship to surrounding phrases. Put interpretation editing and the A/B comparison close to the paragraph.

A compact piano roll or contour display with note labels is sufficient for the first demonstration. Staff notation can be added when it improves George's use of the tool. He should be able to follow the musical argument without reading staff notation fluently.

Use accessible contrast and labels alongside color. Make the distinction between musical evidence and interpretive prose visible through plain wording such as “What happens,” “Why this reading,” and “One way to hear it.” Keep implementation metadata in an expandable details area.

## 3. Meaning, grammar, and evidence

### 3.1 What “language” means here

The project explores a constructed descriptive language for musical relationships and expressive development. Its symbols should help organize and manipulate music. Its prose can help a listener experience those relationships as connected intention.

The prototype is not a demonstration that every musical interval has a universal verbal meaning, that a melody encodes a uniquely recoverable English sentence, or that the system knows the composer's private intention. Those stronger claims are not required for a useful product and should not be implied by the interface.

The unit of meaning can be a motif, gesture, phrase, transition, or return. Do not force one English word per note. A note's role can depend on its harmony, rhythm, register, duration, surrounding notes, and earlier events.

### 3.2 Keep four layers separate

For this prototype, use the following four-layer design. This taxonomy is a handoff recommendation, not an earlier agreed architecture.

| Layer | Example | Evidence and editing rules |
|---|---|---|
| **Musical events and supplied context** | A C5 lasts four quarter-note units over a supplied C-major chord | Preserve source identity, event IDs, timing, and who supplied the context. |
| **Observations and analysis** | C5 is scale degree 1 in the declared key and the root of that chord | Computed relative to explicit assumptions; link to events and context IDs. |
| **Musical function or gesture** | This ending supports an arrival reading after the preceding dominant | Interpretive proposal; explain supporting observations and retain alternatives. |
| **Narrative metaphor** | “There—we’ve arrived.” | One authored or generated reading; link to the gesture and its musical span. |

Film associations, titles, lyrics, and scene descriptions form an additional **contextual input**, with their own provenance. They must not silently substitute for analyzing the supplied music.

### 3.3 Connectedness is part of the representation

A later clause should know which earlier clause, phrase, or motif it develops. Represent relationships such as `continues`, `repeats`, `contrasts_with`, `transforms`, and `answers`. “Returns” must identify what returns. “Expands” must identify what grew: register, duration, rhythmic activity, interval size, or another explicit feature.

A useful structural explanation might say:

> The opening establishes an idea. The next phrase repeats it but changes the ending, so it remains open. The following phrase carries the same shape into a higher register. The final harmonic turn and held note support an arrival.

An imagined voice can then render that progression as connected speech. The relationship graph and supporting music should remain available beneath the prose.

### 3.4 Uncertainty and disagreement

Use explicit origins such as `source_notated`, `user_supplied`, `fixture_defined`, `computed`, `heuristic_proposal`, and `human_interpretation`. An exact interval calculation does not need an invented percentage confidence. An uncertain harmonic or phrase analysis should record its method, alternatives, and unreviewed/reviewed status.

Numeric similarity scores may be useful for motif comparison if their definitions are shown. They are not probabilities that a narrative reading is true. Library key-analysis scores likewise should not be relabeled as calibrated probabilities. The music21 key documentation exposes alternate analyses and several scores; their existence supports retaining alternatives rather than pretending certainty. [T9]

George can disagree with an interpretation without changing the notes. When he corrects key, harmony, or segmentation, recompute dependent observations and mark affected interpretations for review. Preserve his prior wording and changes.

## 4. Williams proof-of-concept sequence and source handling

### 4.1 Preserve the earlier suggested sequence

| Proposed example | Purpose in this project | Evidence needed |
|---|---|---|
| *Close Encounters* five-note signal | Small warm-up for relationships and identity | Exact selected version; pitch/rhythm source. Harmony and film meaning require additional context. |
| A complete *Raiders March* musical paragraph | Main test of continuity across phrases | A specific complete passage, edition/arrangement, melody, timing, and harmonic context. |
| *Hedwig’s Theme* | Test whether the vocabulary handles contrasting material | A specific passage and reliable notation; include chromatic/spelling information when available. |

These are proposed validation targets from v2, not completed analyses. Do not invent their notes, keys, measures, tempi, or source timestamps from title recognition. Do not treat a short signal as sufficient evidence for a whole composer's grammar.

For *Raiders*, choose a complete musical thought after inspecting the actual source. Do not hard-code “eight bars” as the boundary merely because the synthetic fixture has eight bars.

### 4.2 Source records

For each source, record title, composer attribution, arrangement/edition, source format, provenance or local path, content hash, selected part/voice, selected span, and any modifications. Distinguish an orchestral score, piano reduction, lead sheet, manually entered melody, MIDI performance, and commercial recording.

A piano reduction can support observations about that reduction. It cannot by itself establish the original orchestration. Synthesized playback is a rendering of the supplied representation, not the original recording.

Use the synthetic fixture as the bundled development example. For Williams material, prefer files George supplies or sources with documented permission appropriate to the intended use. Keep source, redistribution status, and training eligibility separate; possession of a file does not establish every later use. Unknown eligibility should remain unknown. This is an engineering provenance policy, not a legal conclusion about fair use, licensing, or model training.

Do not make score acquisition, scraping, or model training part of the first build. No Williams score or recording is included in this handoff.

### 4.3 Validation sequence

First establish the product loop with the synthetic passage. Then add available Williams excerpts with source-specific annotations. For each example, separate findings supported by the notes, findings requiring harmony, findings requiring instrumentation, and associations requiring the film context.

Try one reading with the title and film context hidden. Then enable the contextual layer and note what changes. This helps reveal whether the system is responding to musical relationships or merely repeating an association with a familiar title.

## 5. Functional scope and priorities

### 5.1 First complete demonstration — required

- Load the bundled synthetic passage.
- Play melody and simple supplied accompaniment; allow melody-only listening.
- Show note/chord position and four seeded phrase spans during playback.
- Compute the fixture's interval, repetition, transposition, and chord-membership observations.
- Display a complete connected paragraph with phrase/evidence links.
- Allow editing of interpretation text and phrase boundaries.
- Compare the original ending against one precisely defined harmony change.
- Recompute affected observations and identify the interpretation needing review.
- Save/reload source context, edits, annotations, and the chosen reading.
- Run locally without a model API key or paid service.

This demonstration may use an authored paragraph. Label it as authored. It must still use real event data and computed evidence, and the A/B change must produce an audible and analytical difference.

### 5.2 First reusable prototype — next

Add clean MusicXML import, explicit melody-part selection, editable key/harmony, basic phrase suggestions, and annotations for at least one additional supplied passage. Support unknown harmonic context. Export the project's JSON and a musical rendering in a supported format.

Add MIDI import with documented quantization and spelling assumptions after the MusicXML route is dependable. Generalize beyond the original fixture without claiming fully automatic interpretation of arbitrary orchestral scores.

### 5.3 Reverse direction — staged

Start with controlled variation of a known passage. Next implement a small symbolic gesture plan with explicit parameters and a deterministic realization method. Return the generated events and a report of the constraints they satisfy.

An unconstrained prompt such as “make this more hopeful” should first resolve to concrete choices the user can inspect. Do not silently equate a mood word with one harmony or interval.

### 5.4 Later research capabilities

Extend into corpus comparison, recurring motif families, harmonic and rhythmic distributions, orchestration, learned sequence models, and richer language interfaces after the early listening experience is useful. Audio transcription, score-image recognition, orchestral synthesis, cloud accounts, and large-scale model training are outside the first demonstration.

## 6. Fully specified synthetic demonstration

### 6.1 Purpose and notation

This melody was authored for the handoff as a synthetic educational fixture. It is **not John Williams music** and has not been checked for uniqueness against existing compositions. Its purpose is to exercise repeat recognition, transformation, harmony sensitivity, connected interpretation, and playback alignment.

Use C major as a **declared context**, 4/4, and quarter note = 96 BPM. C4 means MIDI note 60. Parenthesized numbers below are durations in quarter-note units. All notes are newly articulated; there are no ties, pickups, repeats, or tempo changes in this fixture.

| Bar | Supplied chord | Melody, in order | Main inspectable relationship |
|---|---|---|---|
| 1 | C | C4 (1), E4 (1), G4 (2) | Opening shape A. |
| 2 | G | A4 (1), G4 (1), D4 (2) | Different contour over a dominant chord. |
| 3 | C | C4 (1), E4 (1), G4 (2) | Exact return of bar 1. |
| 4 | G7 | A4 (1), G4 (1), D4 (1), B3 (1) | Related response with a changed ending. |
| 5 | F | F4 (1), A4 (1), C5 (2) | Bar 1 transposed up five semitones. |
| 6 | Dm7 | E5 (1), D5 (1), A4 (2) | Highest pitch, followed by descent. |
| 7 | G7 | D5 (1), C5 (1), B4 (1), D5 (1) | Stepwise descending motion within the bar, then a rise. |
| 8 | C | C5 (4) | Held tonic over tonic harmony. |

For deterministic accompaniment, use the following voicings, each held for its bar: C = C3–E3–G3; G = G2–B2–D3; G7 = G2–B2–D3–F3; F = F2–A2–C3; Dm7 = D3–F3–A3–C4. Mark these voicings as fixture-defined playback material. Keep accompaniment quieter than the melody and identical between comparisons except for the intended edit. Normalize overall chord gain where practical: C has three voices and G7 has four, so equal per-note velocity need not yield equal loudness. Voice count changes as part of the chosen harmonic realization; do not present this as a perfectly isolated laboratory stimulus.

### 6.2 Fixture invariants

- Eight bars contain 32 quarter-note units and 24 melody note events.
- At quarter note = 96, the scheduled passage lasts 20 seconds before any synthesizer release tail.
- The lowest melody note is B3; the highest is E5; the range is 17 semitones.
- Bars 1 and 3 match exactly in pitch and duration.
- Bar 5 matches bar 1 after adding five semitones to each pitch, with durations unchanged.
- Seed phrase spans at quarter-note offsets `[0,8)`, `[8,16)`, `[16,24)`, and `[24,32)`. Each lasts five seconds at the initial tempo. Label the boundaries as manually seeded.

These are calculations from the fixture, not empirical findings about Williams.

### 6.3 Musical interpretation boundaries

B3 at the end of bar 4 belongs to the supplied G7 chord while remaining scale degree 7 in C major. Chord membership therefore does not mean tonic arrival. The following F4 is six semitones above B3; this boundary is **not** a direct B-to-C leading-tone resolution.

A4 in bars 2 and 4 lies outside the supplied G/G7 pitch sets; E5 in bar 6 lies outside the Dm7 pitch set. They can be described as possible ninth-related colors in context. The direct computation is “outside the supplied chord pitch set,” not “wrong note.”

The D5–C5–B4 segment in bar 7 supports a passing-tone interpretation for C5. That is an analytical candidate, separate from the exact event sequence and chord-membership calculation.

Bars 6–8 supply ii7–V7–I under the declared key. The final long C supports an arrival reading. Do not make an automatic perfect-authentic-cadence claim from chord symbols and melody alone; distinguish the supplied musical source from the fixture's chosen playback voicings.

### 6.4 Authored connected reading

Use this as the first demonstration paragraph, clearly labeled as an authored demonstration reading. Its origin is `handoff_authored`; it was written for this handoff, not supplied by George:

> Let me show you where we can go. You recognize the idea now, although we have not quite found our footing. Let’s try it from a new place and reach a little further. There—we’ve arrived.

| Clause | Phrase | Supporting observations | Proposed function |
|---|---|---|---|
| “Let me show you where we can go.” | Bars 1–2 | Opening arpeggio, followed by different motion over G | Introduce and continue. |
| “You recognize the idea now, although we have not quite found our footing.” | Bars 3–4 | Exact return of A; changed ending on B over G7 | Revisit while leaving the passage open. |
| “Let’s try it from a new place and reach a little further.” | Bars 5–6 | A transposed upward; the phrase reaches E5 | Develop familiar material in a higher register. |
| “There—we’ve arrived.” | Bars 7–8 | Dominant-to-tonic progression and held tonic | Arrive and allow the ending to settle. |

The musical evidence supports the relationships in the reading. It does not establish those English sentences as the uniquely correct meaning of the notes. George should be able to save a different continuous reading using the same observations.

### 6.5 Required A/B comparison

Keep the entire melody, meter, tempo, and duration unchanged. Change **only the final chord** from C to G7, using the declared accompaniment voicing for each chord.

| Result | Version A: final C | Version B: final G7 |
|---|---|---|
| Final melody pitch | C5 | C5 |
| Key-relative degree | 1 in declared C major | 1 in declared C major |
| Relationship to final chord | Chord root | Fourth/eleventh above G; outside the supplied G7 pitch set |
| Harmonic ending | Moves to tonic | Retains dominant harmony |
| Possible reading | Arrival | A more open ending or continued need to settle |

Version B must change the accompaniment audio, not merely the chord label. The melody-only rendering should be identical between A and B. Recompute chord-relative observations while retaining unchanged melody facts. Mark the previous arrival metaphor as needing review and offer an editable alternative, such as “We are nearly there, but I still have something to say.”

Do not automatically label the final C as a formal suspension; that label requires contextual preparation and resolution. The comparison demonstrates a change in the musical support for a reading, not proof of a universal emotional response.

### 6.6 Second transformation when ready

Transpose melody, chords, and key together by a chosen interval. Verify that absolute pitches change while relative melodic intervals, the repeat/transformation relationships, scale degrees, and the connected structural account remain equivalent. Use this to show the difference between a particular set of pitches and a reusable relational description.

## 7. Proposed musical language and bidirectionality

### 7.1 Start with a small vocabulary

The initial vocabulary should describe relationships the prototype can inspect. Keep machine-readable operations distinct from interpretive labels.

| Category | Initial vocabulary | Required parameters or evidence |
|---|---|---|
| Event facts | Pitch, duration, rest, onset, interval, contour | Event IDs and exact values. |
| Pattern relationships | Exact repeat, transposition, rhythmic match, changed ending | Two spans, matching rule, differences. |
| Harmonic relationships | Scale degree, chord membership, chord-relative interval | Explicit key/chord context and spelling assumptions. |
| Musical gestures | Establish, continue, revisit, transform, contrast, arrive, remain open | Supporting observations and phrase/gesture references. |
| Discourse relationships | Continues, answers, develops, contrasts with, returns to | Links to earlier phrases or clauses. |
| Realization operations | Place motif, transpose, repeat, replace harmony, change duration, hold pitch | Concrete source material, offsets, pitches, durations, and bounds. |

These categories are proposed vocabulary. They are not automatically discovered universal musical words. Add new terms when an example needs them and the term can be explained. A token list that grows without improving hearing or manipulation is not progress.

Avoid a single opaque “tension” score initially. Show relevant components separately: harmonic support, melodic motion, register, rhythmic activity, and preparation/arrival evidence. A scalar can be explored later with an explicit definition and evaluation.

### 7.2 Forward direction

The forward path is:

1. Preserve the source and parse musical events.
2. Establish or solicit the local context needed for the analysis.
3. Compute observations and compare patterns.
4. Propose phrase functions and relationships.
5. Produce or edit a connected structural account.
6. Render an optional narrative metaphor linked to that account.

Each stage must remain inspectable. The final prose must not be the only stored result.

### 7.3 Two different reverse-direction promises

**Event reconstruction:** The supported canonical event representation can be rendered or exported while preserving its specified pitches, onsets, durations, and parts. Define the supported projection precisely. Do not promise identical source-file bytes, full engraving preservation, or recovery of information absent from a MIDI file.

**Gesture realization:** A high-level description can yield one or several musical realizations satisfying selected constraints. It generally does not identify one unique original score. Report the concrete constraints used, the method/version, any seed, the generated events, and which conditions were satisfied.

Preserve this distinction in both documentation and UI. It allows v1's bidirectional ambition to become experimentally useful without claiming a lossless English-to-music inverse.

### 7.4 First reverse operation

The required A/B harmony edit in Section 6 is the first reverse operation: a symbolic change creates different music and different evidence. Store it as an explicit variation request, for example:

```json
{
  "schema_version": "0.1",
  "operation": "replace_harmony",
  "source_project_id": "synthetic-demo-01",
  "source_revision": 1,
  "span_q": {"start": "28", "end": "32"},
  "replacement": {"root": "G", "quality": "dominant_seventh"},
  "preserve": ["melody", "tempo", "meter", "phrase_boundaries"]
}
```

The actual implementation must resolve the replacement chord into playable accompaniment and record the changed event IDs. Editing the caption alone does not implement this operation.

### 7.5 A bounded realization plan after the demo

Implement a small JSON plan before creating a new free-form programming language. A later plan might state:

- Use C major, 4/4, 96 BPM, and a sixteen-quarter-note span.
- Place a supplied four-beat motif at offset 0 over C.
- Place that motif transposed up five semitones at offset 4 over F.
- Use a specified preparation figure at offset 8 over G7.
- Hold C5 for four beats at offset 12 over C.

This demonstrates symbolic control. It is not evidence of learned composer style or open-ended semantic composition. Additional parameters can allow choices among several endings while preserving rhythm, range, or a motif identity.

When a request is infeasible, return the unmet constraints and a specific alternative. Never silently drop constraints and report success. Re-analyze the output to verify the features the generator claims to realize.

## 8. Build milestones and first-session execution

### 8.1 Milestones

| Milestone | Deliverable | Exit criterion |
|---|---|---|
| **M0 — Orient and define** | Repository inventory, minimal schema, selected stack, original fixture | The receiving agent understands what exists and can load validated event data. |
| **M1 — Complete listening demo** | The Section 6 passage, playback, connected paragraph, evidence, A/B edit, persistence | George can perform the entire interaction in Section 2.2. |
| **M2 — Reusable passage workbench** | MusicXML import, part selection, editable context, second example, export | The same workflow works on a supported passage beyond the original fixture. |
| **M3 — Williams validation** | Source-backed annotations for the proposed examples as available | Two or three continuous, inspectable readings have been evaluated; unresolved inputs are documented. |
| **M4 — Symbolic realization** | Small gesture/operation plans, reproducible output, constraint checks | A plan produces an audible result whose claimed properties are verified. |
| **M5 — Research expansion** | Reviewed corpus, baselines, composer comparisons, learning experiments | Evidence supports the next research question or model investment. |

M3 depends on appropriate source material. M2 and M4 can proceed with other documented examples while Williams sources remain pending. Neither the absence of those sources nor a missing model API key should block M1.

### 8.2 First coding session

Read the local repository instructions and inspect existing files, dependencies, commands, and git status. Keep that inventory scoped to the current project; do not conduct a broad search of George's machine or unrelated repositories. If a working implementation exists, evaluate it against this handoff before replacing anything.

Create the smallest vertical implementation that loads the synthetic fixture, schedules its actual notes, shows phrase/evidence links, and stores an interpretation. Then add the final-chord A/B operation and save/reload. Verify the musical invariants and the browser interaction. Keep a short decisions file as choices are made.

Provide a documented local launch command suitable for George's environment. His known setup includes Windows and VS Code, but the receiving environment must be inspected rather than assumed. Prefer cross-platform commands and avoid requiring a GPU or a paid service.

If a dependency or browser capability is blocked, preserve a runnable core and report the precise missing step. Do not describe an unverified browser path as completed. Continue with the parts that can be completed safely and usefully.

### 8.3 What to return after M1

Return the launch command, actual local URL if running, completed behaviors, meaningful checks performed, and a short list of unresolved limitations. Demonstrate the final-chord comparison and explain which observation changed. Identify authored annotations and automatic results separately.

Ask George for musical feedback on the experience: Does the paragraph feel connected? Does the evidence help him hear something? Does the changed harmony alter the reading in a way he can perceive? These are refinement questions after a working result, not prerequisites to begin coding.

## 9. Default technical architecture

### 9.1 Stack recommendation

Use an existing suitable stack if one is present. For a new repository, the following is a pragmatic default; no specific package version has been approved or verified as the required version for George's machine.

| Component | Default | Responsibility |
|---|---|---|
| Musical core | Python with music21 | Symbolic import/export, intervals, pitches, chords, analysis helpers. |
| Validated models | Pydantic or an equivalent already in use | Canonical data and API validation. |
| Local API | FastAPI | Import, analyze, save, compare, and export. |
| Browser interface | React, TypeScript, Vite | Playback controls, phrase timeline, explanations, editing. |
| Audio | Tone.js with local synthesis | Schedule melody and accompaniment from canonical events. |
| Initial display | SVG timeline/piano roll | Inspect timing, pitch movement, and phrase relationships. |
| Optional notation | OpenSheetMusicDisplay | Display supplied MusicXML when staff notation adds value. |
| Persistence | Versioned JSON plus local source files | Save projects and revisions without requiring a database. |

The music21 documentation supports MusicXML/MIDI import and export and a general parsing interface. Its Roman-numeral facilities represent chords relative to keys. These are useful building blocks; the evidence/interpretation layers remain project work. [T1, T2]

Tone.js provides a shared scheduling timeline and audio-clock event timing. OpenSheetMusicDisplay can load and render MusicXML in an HTML container. [T5, T7]

Check current compatible dependencies in the receiving environment and commit a lockfile. Do not copy an old API signature from this document without verifying it against the installed version.

### 9.2 Keep the boundaries simple

The Python core should be callable without the browser. React should consume validated events and analysis results, rather than calculate harmonic facts independently. The same canonical events should drive the display, playback, analysis, and export so they do not drift apart.

Use a local backend bound to loopback. During development, use the frontend's local proxy; a packaged local build can serve the static frontend from the backend. No hosted infrastructure is needed for the first version.

Separate source data, derived results, and user annotations. Prefer ordinary files until the corpus is large enough to justify a database. Use atomic writes and explicit project revisions so an interrupted save does not silently corrupt the current project.

### 9.3 Suggested module responsibilities

| Suggested location | Responsibility |
|---|---|
| `engine/models.py` | Canonical events, context regions, observations, interpretations, plans. |
| `engine/importers/` | MusicXML and later MIDI adapters; source-specific warnings. |
| `engine/features.py` | Exact event and pattern calculations. |
| `engine/interpretation.py` | Gesture proposals and connected structural account. |
| `engine/variations.py` | Controlled edits and bounded realizations. |
| `engine/storage.py` | Save/load, revisions, source references. |
| `engine/api.py` | Narrow local API. |
| `web/src/audio/` | Scheduling, transport lifecycle, active notes. |
| `web/src/components/` | Timeline, paragraph, evidence, comparison, annotation editing. |
| `fixtures/` | Synthetic examples and expected observations. |
| `tests/` | Small set of behavior/invariant tests. |
| `docs/` | Decisions, data contract, known limits, evaluation notes. |

These are responsibility suggestions, not a mandate to create empty modules. Prefer a small working implementation over a sprawling skeleton.

### 9.4 Narrow interface contract

The core should expose operations equivalent to `load_project`, `import_source`, `analyze`, `save_annotations`, `apply_variation`, and `export_project`. Use project IDs and revisions rather than trusting arbitrary filesystem paths from the browser. Return structured validation errors with the affected field or event.

A language-model adapter is optional and isolated. It should not be required to compute features, run the demo, or preserve annotations. No vector database, remote orchestration service, or custom training service is necessary for M1–M2.

## 10. Canonical data and annotation contracts

### 10.1 Timing and pitch conventions

Use quarter-note units internally, represented exactly as rational strings such as `"0"`, `"3/2"`, or `"1/3"`. Define and validate the parser. Use floating-point seconds only in the playback adapter. Store tempo in quarter notes per minute or explicitly convert another beat unit before scheduling.

MusicXML encodes duration using divisions per quarter note. This supports an exact rational normalization instead of depending on pixel locations or approximate seconds. [T4]

Use half-open spans: `[start_q, end_q)`. Keep a measure map separate from absolute offsets, especially for pickups. Preserve written pitch spelling when supplied, and store sounding pitch separately for transposing instruments. MusicXML's transposition metadata describes the relation between written and sounding pitch. [T8]

Use stable IDs within a project revision. Re-analysis of unchanged events should not invalidate all references. A musical edit creates a new revision and a mapping from unchanged/changed events; source events remain traceable.

### 10.2 Required entities

| Entity | Minimum contents |
|---|---|
| Project | Schema version, project ID, revision, title, sources, selected passage, analysis runs, annotations. |
| Source | Kind, original filename or identifier, hash, attribution, arrangement notes, provenance, usage metadata. |
| Note/rest event | ID, part/voice, onset, duration, pitch or rest, source locator, origin; ties when present. |
| Context region | ID, span, key/chord/meter/tempo, origin, review state, alternatives if inferred; chord regions also link to realized accompaniment event IDs when playback exists. |
| Phrase | ID, span, label, boundary origin, links to motifs/other phrases. |
| Observation | ID, type, values, evidence event IDs, context IDs, method/version. |
| Interpretation | ID, span, proposed gesture/function, observation references, relation links, origin, review state. |
| Narrative | ID, connected clauses, clause-to-interpretation links, reading mode, author/origin, revisions. |
| Variation/realization | Source revision, requested operation or plan, method/seed, output revision, constraint results. |

Use `null` or an explicit unknown state for unavailable context. An empty value must not silently become C major, 4/4, or an assumed chord. The fixture's defaults apply only to the fixture.

### 10.3 Note-event example

This is an illustrative **single event**, not a complete project file:

```json
{
  "id": "m1n1",
  "kind": "note",
  "part_id": "melody",
  "voice_id": "1",
  "onset_q": "0",
  "duration_q": "1",
  "sounding_midi": 60,
  "written_pitch": {"step": "C", "alter": 0, "octave": 4},
  "source_locator": {"measure_label": "1", "offset_in_measure_q": "0"},
  "origin": "fixture_defined"
}
```

Store rests as explicit events when the supported source provides them. For a sustained tied sound, retain the written components and a tie-group relationship; derive the sustained playback event without losing the source notation. Source locators and normalized timing are different pieces of information.

### 10.4 Observation example

```json
{
  "id": "obs-a-transposed",
  "type": "motif_transposition",
  "source_event_ids": ["m1n1", "m1n2", "m1n3"],
  "target_event_ids": ["m5n1", "m5n2", "m5n3"],
  "value": {"semitones": 5, "durations_equal": true},
  "context_ids": [],
  "method": "exact_pitch_offset_and_duration_match",
  "method_version": "1",
  "origin": "computed"
}
```

This claim is independent of a key estimate. Scale-degree or harmonic-function claims must additionally reference the context they use. For spelled diatonic intervals, record whether spelling was supplied or inferred.

### 10.5 Interpretation and paragraph examples

```json
{
  "id": "gesture-3",
  "phrase_id": "phrase-3",
  "span_q": {"start": "16", "end": "24"},
  "label": "develop_familiar_material_higher",
  "observation_ids": ["obs-a-transposed", "obs-phrase-3-register"],
  "relations": [{"type": "develops", "target_phrase_id": "phrase-1"}],
  "origin": "handoff_authored",
  "review_status": "unreviewed",
  "alternative_readings": ["contrast through a familiar shape in a new register"]
}
```

```json
{
  "id": "reading-demo-a",
  "mode": "musical_metaphor",
  "origin": "handoff_authored",
  "clauses": [
    {"id": "c1", "text": "Let me show you where we can go.", "interpretation_ids": ["gesture-1"], "refers_back_to": []},
    {"id": "c2", "text": "You recognize the idea now, although we have not quite found our footing.", "interpretation_ids": ["gesture-2"], "refers_back_to": ["c1"]},
    {"id": "c3", "text": "Let’s try it from a new place and reach a little further.", "interpretation_ids": ["gesture-3"], "refers_back_to": ["c1", "c2"]},
    {"id": "c4", "text": "There—we’ve arrived.", "interpretation_ids": ["gesture-4"], "refers_back_to": ["c3"]}
  ]
}
```

The examples refer to entities the complete fixture must define. Implement validation that all references exist, span relationships are coherent, and revisions match. Render clauses as one connected paragraph, with selectable spans. Avoid turning the paragraph into a row of isolated mood labels.

### 10.6 Provenance and invalidation

Track who or what supplied each item: original source, fixture, algorithm, language model, or user. Record `user_authored` only for actual user contributions. An assistant-authored example is not human ground truth.

A harmonic-context correction invalidates chord-relative observations in its span and interpretations depending on them, while retaining the existing audio events. An intentional `replace_harmony` musical operation additionally regenerates the linked accompaniment and creates a musical variant. Keep these actions distinct. Neither needs to invalidate unchanged melody absolute-pitch facts. A prose-only edit creates an annotation revision without changing source notes. A key edit affects scale-degree and function analysis, while exact pitch differences remain unchanged.

M1 can recompute directly on each edit. If caching is added, key results by the relevant input revision, context, and method version. Preserve prior interpretations and mark them stale when their dependencies change; do not silently rewrite George's annotations.

## 11. Analysis and import behavior

### 11.1 Deterministic analysis first

Compute absolute intervals, direction, durations, rests, range, exact repeat matches, transposition matches, and membership in supplied chord pitch sets directly from data. Derive scale degrees only when an appropriate tonal context is present. Keep key-relative and chord-relative labels distinct.

Begin motif comparisons within user-selected or seeded spans. Compare an interval sequence and a relative duration pattern, while preserving absolute pitch information for exact matches. Explicitly distinguish exact transposition, contour similarity, rhythmic similarity, and an analyst's broader motif-family judgment. Matching contour alone does not establish motif identity.

Use simple phrase-boundary proposals based on available evidence, such as rests, longer notes, supplied slurs, or repeated patterns. Make boundaries editable. Do not imply successful automatic detection when the displayed boundaries came from the fixture.

### 11.2 Harmonic analysis

Prioritize supplied chord symbols or reviewed annotations. music21 chordification collects simultaneous score contents into vertical slices; those slices are useful input to analysis. Treating every slice as the intended chord progression is a separate inference and may be misleading. [T3]

Represent inferred harmony as a proposal with source span, method, alternatives, and review state. Roman-numeral conversion uses a supplied tonal context; preserve that context and do not interpret a library return value as proof of intended harmonic function. [T2]

When harmony is unknown, analyze contour and rhythm and say what remains unavailable. When a chord changes beneath a held note, evaluate the note against each overlapping harmonic region rather than only at its onset.

### 11.3 Supported input order

1. Canonical fixture JSON with complete declared context.
2. Clean MusicXML containing an explicitly selected melody part/voice.
3. Quantized MIDI with explicit track selection and reviewed assumptions.
4. More complex scores or performed MIDI only after the representation and user correction workflow support them.

MIDI import does not recover original enharmonic spelling, and performed timing can complicate notation inference. The music21 import guide explicitly notes these limitations. Inspect its quantization settings and preserve raw import metadata when offering quantization. [T1, T10]

### 11.4 Import edge cases

| Case | Required first-release behavior |
|---|---|
| Multiple parts or simultaneous voices | Require/retain explicit melody selection; never silently select the highest note everywhere. |
| Pickups and irregular measure labels | Preserve source labels and normalize offsets consistently. |
| Ties and rests | Preserve identity and sounding duration. |
| Tuplets | Retain exact rational timing within the supported representation. |
| Transposing instruments | Distinguish written from sounding pitch. |
| Repeats and alternate endings | Declare written-order playback or implement documented expansion with source mapping. |
| Tempo/meter changes | Support them explicitly, or request a supported excerpt; never silently flatten them. |
| Missing key/chord information | Allow unknown context; make proposals separately. |
| Percussion, microtones, ornaments outside scope | Identify the unsupported material and limit/reject the affected analysis. |
| Compressed MusicXML | Bound file size and archive extraction; disable external resource fetching. |

The initial importer need not handle every complex case. It must surface limitations before showing misleading results. The selected score span and any normalization should be inspectable.

## 12. Playback, editing, and optional language models

### 12.1 Playback contract

Initialize browser audio after a user gesture, and await audio readiness before scheduling. Tone.js documents `Tone.start()` for this purpose. Schedule audio using its audio-clock times rather than a UI timer. [T5, T6]

Use canonical event timing for sound and the playhead. Convert quarter-note units consistently; apply tempo scaling once. For the constant-tempo fixture, one quarter-note unit is 60/96 seconds. Derive display position from the same transport clock.

Support Play, Pause, Stop/Restart, phrase selection, and phrase looping. Seeking or switching A/B versions must release active notes and clear obsolete scheduled events. When a selected span begins inside a sustained note, render its remaining overlap; clip or release notes at the selection's end. Filtering only for note onsets inside a span is insufficient. Ensure repeated play clicks do not duplicate playback. Keep melody and accompaniment independently controllable.

A phrase selection is a score-time span. Do not fabricate alignment to a commercial recording. If a recording is added later, give it a separate score-to-performance alignment map with recorded provenance.

### 12.2 Editing contract

Allow George to change phrase boundaries, source context, narrative wording, and the specific musical controls offered by the prototype. Make the scope of a change clear: an interpretation edit, a context correction, or a new musical version.

For A/B comparisons, list the intended changed variable and preserve the other variables. Differences in synthesizer loudness, instrument, or tempo should not accidentally explain the result of an intended harmony comparison. Save each variant as a derived revision linked to its parent.

### 12.3 Optional language-model role

The offline demo uses the authored paragraph and editable structured analysis. An optional model may later propose connected prose from validated observations and relationships. The model must not calculate the musical facts or invent missing source material.

Provide the model with the analyzed passage, known/unknown context, evidence IDs, phrase relationships, and the requested reading mode. Require structured output with referenced IDs. Validate the references and preserve the model/method version and input revision.

The instruction should ask for a continuous thought, temporal continuity, meaningful callbacks, and language tied to observed changes. It should distinguish a structural explanation from a narrative metaphor and avoid claiming composer intent. A valid response can state that the supplied material does not support a requested interpretation.

Supply film context only when that interpretive mode is selected. Keep the core functional without a model key. Any future external model integration should make its data inputs clear and respect the source's intended use; the first build should not silently transmit scores or recordings to a remote service.

### 12.4 Anticipation mode without hindsight

When evaluating a continuation prediction, expose only the prefix available before the cut. Features, motif references, key estimates, model prompts, and caches must honor that cut. Do not use a full-piece analysis to predict an ending it has already seen. Treat forthcoming harmony as unavailable unless the exercise explicitly supplies it.

Offer a small number of plausible continuations and explain the relationships they preserve or change. Separate “possible,” “preferred by this rule/model,” and “what the source actually does.” Reveal the original continuation after the exercise. Avoid presenting one next note as inevitable.

## 13. Acceptance criteria and evaluation

### 13.1 Meaningful technical checks

Test the musical and user-visible risks below. Avoid large test suites that merely restate the implementation.

| Check | Expected result | Stage |
|---|---|---|
| Fixture timing and content | 24 melody events, 32 quarter-note units, 20 seconds at 96 BPM before release; expected pitches and durations retained | M1 |
| Exact musical relationships | Bars 1/3 match; bar 5 is bar 1 plus five semitones with identical durations | M1 |
| Key versus chord relationship | The final C remains scale degree 1 when its chord changes; its chord-relative classification changes | M1 |
| Audible A/B difference | Melody-only audio is unchanged; the final accompaniment changes from C to G7 | M1 |
| Evidence integrity | Every clause, interpretation, observation, and event reference resolves in the correct revision | M1 |
| Editing and persistence | Prose, boundaries, source/context corrections, and variants survive save/reload | M1 |
| Dependency handling | Harmony-dependent readings become stale after the chord edit; unrelated absolute-pitch observations remain valid | M1 |
| Playback lifecycle | Play/pause/restart, looping, seeking, and A/B switching do not double-schedule or leave hanging notes | M1 |
| Unknown context | Missing harmony/key does not produce invented harmonic certainty | M2 |
| Transposition invariance | Transposing melody, harmony, and key together preserves the intended relative relationships | M2 |
| Import fidelity | A small supported example with a rest, tie, pickup, and tuplet preserves normalized timing and source mapping | M2 |
| Bounded export round trip | Supported pitch/onset/duration data are preserved on export/reimport; unsupported metadata loss is disclosed | M2 |
| Generation constraints | Same deterministic plan and method produce the same events; claimed constraints pass re-analysis | M4 |
| Prefix isolation | Predictions cannot access hidden suffix observations, context, or cached interpretations | Anticipation feature |

Do not classify a visual playback animation as proof that sound works. Distinguish automated event-scheduling checks from an actual audible browser check. If audio could not be heard or tested in the receiving environment, say so.

### 13.2 Human evaluation of the product

A valid schema cannot establish that the paragraph is meaningful. Use a short listening review with George after the first complete demonstration:

1. **Continuity:** Does it feel like one developing thought, with a recognizable beginning, development, and ending or intentional openness?
2. **Musical grounding:** Can he hear why a particular clause belongs to its phrase, and inspect the supporting evidence?
3. **Specificity:** Would this reading change if the musical relationships changed, or could it fit almost anything?
4. **Learning value:** Can he explain one new thing he noticed and reproduce or explore it at the piano?
5. **Control:** Does the A/B edit make its intended musical difference, and does the explanation follow that difference?

Keep the evaluation notes. A beautiful paragraph with false musical evidence fails the grounding criterion. A correct note analysis with disconnected prose fails the continuity criterion. The project requires both.

For a simple robustness exercise, replace the final harmony or rearrange two phrases, recompute the analysis, and examine whether the reading changes for identifiable reasons. Retain the original comparison so the system cannot simply produce a fresh story without acknowledging the edit.

### 13.3 Conditions for expanding scope

Before investing in a corpus or model, show the loop working on the synthetic fixture and at least two contrasting supported passages when available. Establish that the representation survives corrections and is useful across examples. Count an authored paragraph as an authored example, not as evidence of automatic narrative generation.

Before claiming a Williams-specific pattern, compare it against suitable non-Williams material. Before claiming better learning or anticipation, design a comparison against a simpler explanation or listening exercise. These are research gates, not requirements to delay the first runnable prototype.

## 14. Research roadmap

### 14.1 Preserve the original research questions

The project can grow into the doctoral/research ambition of v1 through progressively testable questions:

- **Representation:** Can a small vocabulary express recurring melodic, harmonic, rhythmic, and formal relationships without discarding the information needed to inspect them?
- **Interpretation:** Can those relationships support continuous verbal readings that listeners find grounded and useful?
- **Pedagogy:** Do linked explanations improve recognition, recall, anticipation, or deliberate songwriting choices?
- **Composer grammar:** Which patterns recur in the selected Williams material, and which distinguish it from a relevant comparison corpus?
- **Control:** Can symbolic plans reliably produce musical examples with the requested observable relationships?
- **Orchestration:** How do instrument assignment, texture, register, and voicing change an interpretation when suitable full-score data are available?
- **Law and provenance:** What source permissions, attribution, publication, and model-training questions arise for the specific corpus and intended deployment?

These are hypotheses and workstreams, not established findings. The representation may function well as a teaching language even if no universal music-to-prose dictionary emerges.

### 14.2 Separate several kinds of evaluation

| Research question | Suitable evidence | Important control |
|---|---|---|
| Does the parser represent the source correctly? | Event-level comparisons to reviewed notation | Separate notation from performed timing. |
| Are gesture annotations reproducible? | Independent analyst annotations and disagreement records | Do not use one analyst's metaphor as universal ground truth. |
| Is the prose musically grounded? | Evidence audits and phrase-specific listening judgments | Hide titles/film associations in one condition. |
| Does it help George learn? | Repeated personal practice exercises and recorded observations | Separate novelty/enthusiasm from retained capability. |
| Does it help listeners more generally? | A planned participant study with appropriate comparisons | Account for musical training and prior familiarity. |
| Are patterns composer-specific? | Matched comparisons with other composers and forms | Control for genre, arrangement, key, instrumentation, and recurring film themes. |
| Does generation follow instructions? | Constraint checks plus listening evaluation | Compare to a simple rule-based or retrieval baseline. |

An initial personal experiment can guide product design. Broader scientific claims require a study designed for those claims.

### 14.3 Corpus and model progression

Begin with reviewed symbolic examples and human-editable annotations. Record what information each representation preserves and loses. Explore simple motif matching and transition statistics before adding model complexity.

If a corpus later supports training, choose baselines appropriate to its size: explicit rules, retrieval of annotated gestures, simple sequence models, and only then more complex models when they answer a concrete question. The original suggestion of a small Transformer remains an option, not a required first step.

Split evaluation data by composition or related work family when appropriate, not by randomly scattering adjacent bars from the same piece. Check arrangements, transpositions, repeated themes, and duplicate files for leakage. Preserve unseen-composition evaluation if claiming generalization.

A larger file count does not necessarily mean a more independent corpus. A full score and several reductions of the same work may share much of their content. Metadata and provenance are part of the research design.

### 14.4 Scholarly grounding and limits

One primary research starting point is Koelsch and colleagues' 2004 study of semantic priming by music and language. It reports that musical excerpts can influence processing of related target words. That motivates investigating relationships between music and meaning; it does not establish a unique sentence encoded in each melody or validate this proposed vocabulary. [R1]

A later literature review should cover computational musicology, musical expectation and segmentation, motif representation, grammar and semiotics, music-language relationships, controllable symbolic generation, and the legal questions relevant to the actual corpus. This handoff does not substitute for the comprehensive literature review originally contemplated in v1.

## 15. Open decisions and working defaults

| Decision still open | Working default for progress | When George's input matters |
|---|---|---|
| Existing repository or project location | Inspect the current project; preserve suitable existing work | If multiple plausible projects cannot be distinguished. |
| Runtime and framework | Use existing stack; otherwise the local Python/TypeScript recommendation | If his environment cannot support the proposed setup. |
| Exact Williams editions and passages | Use the synthetic fixture; retain named targets as pending | When adding a specific source for analysis. |
| Degree of automation | Computed facts, editable proposals, authored first reading | When choosing how much interpretation to delegate. |
| Musical vocabulary | Small gesture set grounded in examples | After he has heard and used the first examples. |
| Solfège convention | Show scale degrees first; make solfège an explicit configurable convention | Before assuming a minor-key or chromatic syllable system. |
| Notation versus contour display | Start with a labeled timeline; add notation when useful | After seeing which view helps his learning. |
| External model provider | None required | When optional automatic prose adds enough value to justify it. |
| Generation style | Controlled edits and small symbolic plans | Before making composer imitation or full orchestration a goal. |
| Research versus product investment | Establish the listening experience, retain research-ready provenance | After evidence from the first usable version. |

No hardware purchase, subscription, model-training job, external publication, or corpus scraping is needed to establish M1. Do not create these dependencies as implementation defaults.

## 16. Transfer checklist and launch prompt

### 16.1 Expected repository deliverables

The receiving CLI agent should produce a runnable local project, validated synthetic fixture, documented data contract, source/annotation provenance, a small set of meaningful tests, and launch instructions. Maintain a concise decisions file and a limitations/evaluation note as the project evolves.

Keep source files and authored examples identifiable. Preserve George's edits as durable project data. Reuse this handoff as context, but do not claim it is an executable specification or that every recommended file must exist unchanged.

### 16.2 First-deliverable checklist

- [ ] A documented command starts the local application.
- [ ] The synthetic passage plays with correct melody and accompaniment timing.
- [ ] The connected paragraph is visible and linked to phrase spans.
- [ ] Evidence reveals actual notes, relationships, and assumptions.
- [ ] Repetition and transposition observations come from the fixture data.
- [ ] The final-chord A/B edit changes the actual accompaniment.
- [ ] The affected interpretation is updated or marked for review without erasing user edits.
- [ ] Prose and phrase-boundary edits survive save/reload.
- [ ] The UI distinguishes authored examples from automatic analysis.
- [ ] No model API key is required for the complete demonstration.
- [ ] Completed and unverified behaviors are reported accurately.

### 16.3 Prompt George can give the CLI AI

Place this file in the intended project directory, then use:

```text
Read JOHN_WILLIAMS_MUSIC_ENGINE_CLI_HANDOFF.md completely and inspect the
current repository and its instructions.

Build the first complete local version of the John Williams Music Engine.
Preserve both the v1 formal musical-language ambition and the v2 requirement
for a coherent, evidence-linked interpretation of how a melody unfolds.

Start with the synthetic eight-bar fixture and implement Milestone M1:
playback, phrase/evidence links, the connected paragraph, editable annotations,
the final-chord A/B comparison, and save/reload. Use the recommended stack only
if it fits the repository and environment. Compute musical facts from the
events; distinguish those facts from analytical judgments and metaphor.

Make reasonable reversible implementation decisions and record them. Continue
through a working, verified demonstration rather than stopping at a plan or
scaffold. Keep missing Williams source files as a documented dependency for
the named validation examples, while completing the synthetic demonstration.

At the end, give me the launch command, what actually works, how you verified
the musical and user-facing behavior, and the next meaningful milestone.
Identify any behavior you could not verify. Do not claim a trained model,
completed Williams analysis, or universal music-to-English translation.
```

This prompt requests implementation of the first complete milestone. M2–M5 remain the subsequent roadmap, with the specific dependencies described above.

## 17. Source ledger and technical references

### 17.1 Historical sources

| ID | Source available when this document was prepared | What it supports |
|---|---|---|
| C1 | Supplied project-history excerpt, **John Williams Music Engine v1**, March 4, 2026 | Original research concept, intended training, motifs/harmony/orchestration/rhythm, bidirectionality, doctoral/research ambition, prototype question. The full prompt is truncated in the available context. |
| C2 | Retrieved summary of the v1 assistant follow-up, March 4, 2026 local date | Proposed symbolic pipeline, illustrative tokens, short rule/retrieval generation, optional later Transformer, and absence of a recorded final architecture choice. |
| C3 | Supplied project-history excerpt, **John Williams Music Engine v2**, November 13, 2026 onward | Come Fly with Me starting point, musical-learning goals, makeshift-language question, connected-sequence correction, Williams proof-of-concept interest, chat-versus-CLI question. |
| C4 | Retrieved excerpts/summary of v2 assistant follow-ups, November 13–14, 2026 | Connected interpretive example, proposed Close Encounters/Raiders/Hedwig sequence, and recommendation to validate examples before expanding implementation. These are not full transcript or score sources. |
| C5 | Relevant user/project background supplied in the session | Computer-science, filmmaking, IP-law, piano/voice, Song Map, and solfège context; no Song Map repository or implementation was inspected. |

These source labels describe the evidence actually available; they are not fabricated public links or claims that the receiving CLI can access the original chats. The historical excerpts needed for the build have been carried into this document.

### 17.2 Technical primary sources

The following official documentation was checked while preparing the handoff on November 27, 2026. The receiving agent should verify APIs against its installed versions. These sources support specific library/format claims; the architecture and product choices are recommendations made for this project.

- **T1 — music21 import/export guide:** [User’s Guide, Chapter 8: Installing MusicXML Readers and File Formats](https://music21.org/music21docs/usersGuide/usersGuide_08_installingMusicXML.html). Supports symbolic import/export and the stated MIDI-spelling/timing limitations.
- **T2 — music21 Roman numeral API:** [music21.roman](https://music21.org/music21docs/moduleReference/moduleRoman.html). Supports representing chords relative to a key and contextual chord analysis.
- **T3 — music21 chordification:** [User’s Guide, Chapter 9: Chordify](https://music21.org/music21docs/usersGuide/usersGuide_09_chordify.html). Describes reduction of simultaneous score contents to vertical slices.
- **T4 — MusicXML timing:** [MusicXML 4.0: divisions](https://www.w3.org/2021/06/musicxml40/musicxml-reference/elements/divisions/). Defines duration divisions per quarter note.
- **T5 — Tone.js scheduling:** [Transport](https://github.com/Tonejs/Tone.js/wiki/Transport). Describes the shared timeline and precise callback timing.
- **T6 — Tone.js audio startup:** [Autoplay](https://github.com/Tonejs/Tone.js/wiki/Autoplay). Documents user-gesture startup and `Tone.start()`.
- **T7 — Browser notation:** [OpenSheetMusicDisplay](https://opensheetmusicdisplay.github.io/classdoc/classes/OpenSheetMusicDisplay.html). Documents MusicXML loading/rendering in an HTML container.
- **T8 — MusicXML instrument transposition:** [MusicXML 4.0: transpose](https://www.w3.org/2021/06/musicxml40/musicxml-reference/elements/transpose/). Defines the written-to-sounding pitch relation.
- **T9 — music21 keys:** [User’s Guide, Chapter 15: Keys and KeySignatures](https://music21.org/music21docs/usersGuide/usersGuide_15_key.html). Documents key objects, analysis scores, and alternate interpretations.
- **T10 — music21 converter:** [music21.converter](https://music21.org/music21docs/moduleReference/moduleConverter.html). Documents parsing and MIDI quantization options.

### 17.3 Research starting point

- **R1 — Koelsch, S., Kasper, E., Sammler, D., Schulze, K., Gunter, T., and Friederici, A. D. (2004).** “Music, language and meaning: brain signatures of semantic processing.” *Nature Neuroscience*, 7(3), 302–307. DOI: 10.1038/nn1197. [Primary article abstract and bibliographic record](https://pubmed.ncbi.nlm.nih.gov/14983184/). Used narrowly as a starting point for musical-meaning research, not as validation of the proposed engine.

---

**The first result to aim for:** George hears a phrase, follows a connected account of its movement, inspects why that account fits, changes a musical choice, and hears what changed. Preserve that experience as the project grows toward the formal research system imagined in v1.


