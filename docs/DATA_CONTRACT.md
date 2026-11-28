# Data contract (schema 0.1)

The authoritative definitions are in `engine/models.py` (Pydantic, `extra="forbid"`).

## Conventions
- **Time:** quarter-note units as exact rational strings (`"0"`, `"3/2"`). Floating-point seconds exist only in `web/src/audio/player.ts`.
- **Spans:** half-open `[start, end)`. The measure map (`passage.measure_map`) is kept separate from absolute offsets.
- **Pitch:** `sounding_midi` plus `written_pitch {step, alter, octave}` when it is supplied. When spelling is missing it is inferred with sharps, and the inference is reported.
- **Unknown context:** `value: null`. It never falls back to C major or a default chord.
- **Origins:** `assistant_authored` (example annotations written by Claude), `fixture_defined`, `computed`, `heuristic_proposal`, `handoff_authored`, `user_authored`, `user_supplied`, `variation_operation`, `computed_default_voicing`, `source_notated`.

## Stored entities (per project)
`Project` → `sources[]`, `parts[]`, `passage`, `versions[]`, `active_version_id`, `revision`.

`MusicalVersion` holds the music (`events[]`, `contexts[]`) and its annotations (`phrases[]`, `interpretations[]`, `narratives[]`). A derived version also has `parent_id` and a `variation` record: the request, the method and its version, changed context IDs, removed and added event IDs, and constraint results.

`ContextRegion` (key, chord, meter, tempo) holds `span`, `value`, `origin`, `review_status`, `supplied_by`, and `realized_event_ids` (for chords: the accompaniment events that sound it). It also keeps a `history` of replaced values.

`Interpretation` holds `phrase_id`, `label`, `description`, the cited `observation_ids`, `relations[]` (`repeats`, `answers`, `develops`, `transforms`, `continues`, …, each with a target phrase and the feature it names), `alternative_readings[]`, `evidence_snapshot {obs_id: fingerprint}`, `review_status` and `snapshot_revision`.

`Narrative` holds `clauses[]`. Each clause has `text`, `interpretation_ids`, `refers_back_to` (earlier clauses only) and a `history` of wording revisions with their origins.

## Derived (recomputed each analysis, never stored)
Each observation has `id`, `type`, `summary`, `value`, `evidence_event_ids`, `context_ids`, `method`, `method_version`, `origin` and `fingerprint`.
The fingerprint hashes the type, value, evidence, the values of the contexts used, and the method version.

Observation types:
- `passage_summary`, `melodic_interval`, `scale_degree`
- `chord_position` (one per overlapping chord region), `roman_numeral`, `harmony_motion`
- `chord_outline`, `segment_comparison` (bar pairs and phrase pairs: exact repeat, transposition, changed ending, contour/rhythm match), `rhythm_groups`
- `register_extreme`, `phrase_register`, `phrase_ending`
- `non_chord_tone_candidate` (heuristic), `degree7_continuation`

Other derived outputs:
- `proposals[]`: per phrase, the ending rule result with its trace, plus relations to earlier phrases.
- `structural_account`: template clauses, each with the observation IDs it uses.
- `interpretation_status`: whether each interpretation is current or needs review.
- `validation`: reference integrity.

## Imported passages
- `Event.tie_components[]` holds the written pieces `{onset_q, duration_q, measure_label}` of a sustained event derived from tied notes.
- `ContextRegion.alternatives[]` holds rule-based proposals for an unknown context, such as key candidates with a correlation score.
- `Project.notes[]` lists every import normalization or limitation.
- Mid-bar chord regions get IDs such as `chord-8b`.

## Variation request (first reverse operation)
```json
{"operation": "replace_harmony", "source_project_id": "synthetic-demo-01", "source_revision": 0,
 "source_version_id": "A", "span_q": {"start": "28", "end": "32"},
 "replacement": {"symbol": "G7", "root": "G", "quality": "dominant_seventh"},
 "preserve": ["melody", "tempo", "meter", "phrase_boundaries"]}
```
The span must cover whole chord regions exactly. The voicing comes from `passage.voicings` when it is declared there; otherwise a documented default close voicing is used. The operation refuses to report success if any constraint check fails.

## API (127.0.0.1 only)
| Method | Path | Purpose |
|---|---|---|
| GET | `/api/projects/{id}` | project + analyses + comparisons + history |
| POST | `/api/projects/{id}/edits` | `{base_revision, version_id, ops[]}`: `edit_clause`, `add_narrative`, `start_reading`, `set_active_narrative`, `rename_narrative`, `mark_reviewed`, `set_phrase_boundaries`, `set_key`, `set_active_version` |
| POST | `/api/projects/{id}/variations` | `replace_harmony` |
| POST | `/api/projects/{id}/revert` | restore an earlier revision's content as a new revision |
| POST | `/api/projects/{id}/reset` | reset to the bundled fixture (history kept) |
| GET | `/api/projects/{id}/export` | JSON download |
| GET | `/api/projects/{id}/export.musicxml?version=A` | bounded MusicXML export (`X-JWME-Not-Preserved` header) |
| POST | `/api/import` | `{filename, data_base64}` lists parts; adding `part_index` (plus title/attribution) creates the project |

Errors are returned as `{detail: {field, message}}`, with status 404, 409 (stale revision) or 422.
