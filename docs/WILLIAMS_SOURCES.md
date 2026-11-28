# Williams validation — targets, sources, and the private-source rule (M3)

**No John Williams score is included in this repository, and none has been analysed yet.** Every Williams
theme is under copyright. The repo is public and the demo site is public, so the engine enforces a rule:
a passage may be committed or published only when **every** source says `usage.redistribution: "allowed"`.

- Williams imports default to `not_allowed`. They live under `data/`, which is git-ignored.
- The hosted snapshot and the committed fixtures are checked by tests, and the build refuses anything else.

This is an engineering safeguard, not a legal opinion.

## Targets
The full list is in `fixtures/catalog.json`. It holds titles, films, years and the questions to test. **It contains no notes.**
In the app, open **Williams targets & comparisons**. From the command line, run `python -m engine catalog`.

| # | Target | Work (year) | What it tests |
|---|---|---|---|
| 1 | Five-note signal | Close Encounters of the Third Kind (1977) | identity of a short motif; repeats vs transpositions |
| 2 | Raiders March, one complete paragraph | Raiders of the Lost Ark (1981) | continuity across phrases (the main test) |
| 3 | Hedwig's Theme | Harry Potter and the Philosopher's Stone (2001) | chromatic spelling, minor-mode handling |
| 4 | Main Title theme | Star Wars (1977) | register and leaps; changed endings |
| 5 | The Imperial March | The Empire Strikes Back (1980) | harmony vocabulary (root motions) against supplied chords |
| 6 | Flying Theme | E.T. the Extra-Terrestrial (1982) | register development across phrases |
| 7 | Theme from Jurassic Park | Jurassic Park (1993) | phrase pairing, cadence preparation |
| 8 | Theme from Schindler's List | Schindler's List (1993) | contrast with the fanfare themes |
| 9 | Superman March theme | Superman (1978) | shared vs specific behaviour with Raiders |
| 10 | Shark motif | Jaws (1975) | rhythm and repetition stress test |

Targets 1–3 keep the order proposed in v2. The questions are **hypotheses to test, not findings**.
Do not infer notes, keys, measures or tempi from a title.

## How to supply a source (George)
1. Get the music legitimately: a licensed printed or digital edition (songbook, lead sheet or piano reduction from an authorised publisher or retailer), or a licensed score service. Check each vendor's terms; personal study use is usually what they grant.
2. Enter the passage in MuseScore (free notation software) from your copy, with the melody plus chord symbols. Export it as MusicXML (`.musicxml` or `.mxl`).
3. In the workbench, open **Williams targets & comparisons → Import score…** next to the target.
   - Choose the melody part and, optionally, a measure range.
   - Leave "May this source be shared?" at **no**.
   - From the command line: `python -m engine import file.musicxml --part 0 --measures 9-16 --catalog jw-raiders-march --redistribution not_allowed --composer "John Williams" --provenance "<edition, page>"`
4. Record the edition or arrangement in the provenance field. A piano reduction supports claims about that reduction only.

Unofficial uploads on sharing sites are usually unlicensed transcriptions. Don't use them as the source of record.

## Comparison set (public-domain compositions)
Before claiming anything is Williams-specific, compare with suitable non-Williams material (handoff §13.3).
**Build** in the app, or `python -m engine build-comparison`, creates these passages from music21's bundled corpus:

- Foster, *Jeanie with the Light Brown Hair*, bars 1–8. This one has chord symbols.
- Johnson, *Lift Every Voice and Sing*, bars 0–8.
- Liliʻuokalani, *Aloha ʻOe*, bars 4–11.
- Schubert, *Der Lindenbaum*, bars 8–16.

The compositions are public domain in the US, but the music21 encodings carry the corpus licence. They are therefore built locally and kept private too.

## Passage profiles
**Passage profiles** compute defined melody measures for every passage side by side:
- range
- step, leap and repeated-pitch shares
- largest leap
- share of bars reusing earlier material
- rule-based phrase endings

The definitions are in `engine/profiles.py`. These numbers describe the chosen passages only. Ten passages cannot establish a composer's style; that needs the research design in handoff §14.

## Suggested protocol per Williams example (handoff §4.3)
1. First, make a reading with the title and film hidden: the structural account plus your own clauses. Then turn context on and note what changes.
2. Separate what the notes support from what needs harmony, instrumentation, or the film.
3. Compare the profile with the comparison set before claiming anything is characteristic.
