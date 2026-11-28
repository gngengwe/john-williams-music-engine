"""Canonical, validated project data (schema 0.1).

Four layers are kept separate:
  1. Musical events and supplied context   -> Event, ContextRegion
  2. Observations (computed, never stored as truth) -> engine.analysis
  3. Musical function / gesture proposals   -> Interpretation
  4. Narrative metaphor                     -> Narrative / Clause

Stored entities only hold layers 1, 3 and 4 plus provenance. Observations are
recomputed from events + context on every analysis, so they cannot drift from
the music.
"""

from __future__ import annotations

from typing import Any, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from .rational import is_rational_string, parse_q

Origin = Literal[
    "source_notated",
    "user_supplied",
    "user_authored",
    "fixture_defined",
    "computed",
    "computed_default_voicing",
    "heuristic_proposal",
    "handoff_authored",
    "assistant_authored",
    "human_interpretation",
    "variation_operation",
]

ReviewStatus = Literal["unreviewed", "reviewed"]


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Span(Strict):
    """Half-open span [start, end) in quarter-note units."""

    start: str
    end: str

    @field_validator("start", "end")
    @classmethod
    def _rational(cls, v: str) -> str:
        if not is_rational_string(v):
            raise ValueError(f"span bound must be a rational string, got {v!r}")
        return v

    @model_validator(mode="after")
    def _ordered(self) -> "Span":
        if parse_q(self.start) >= parse_q(self.end):
            raise ValueError(f"span start {self.start} must be before end {self.end}")
        return self


class WrittenPitch(Strict):
    step: Literal["C", "D", "E", "F", "G", "A", "B"]
    alter: int = 0
    octave: int


class SourceLocator(Strict):
    measure_label: str
    offset_in_measure_q: str


class Event(Strict):
    id: str
    kind: Literal["note", "rest"]
    part_id: str
    voice_id: str = "1"
    onset_q: str
    duration_q: str
    sounding_midi: Optional[int] = None
    written_pitch: Optional[WrittenPitch] = None
    velocity: float = Field(0.8, ge=0, le=1)
    source_locator: Optional[SourceLocator] = None
    origin: Origin
    tie: Optional[Literal["start", "continue", "stop"]] = None
    # For a sustained event derived from tied notes: the written components
    # (onset, duration, measure) as they appear in the source.
    tie_components: list[dict[str, str]] = Field(default_factory=list)

    @field_validator("onset_q", "duration_q")
    @classmethod
    def _rational(cls, v: str) -> str:
        if not is_rational_string(v):
            raise ValueError(f"timing must be a rational string, got {v!r}")
        return v

    @model_validator(mode="after")
    def _note_has_pitch(self) -> "Event":
        if parse_q(self.duration_q) <= 0:
            raise ValueError(f"event {self.id}: duration must be positive")
        if self.kind == "note" and self.sounding_midi is None:
            raise ValueError(f"note event {self.id} needs sounding_midi")
        if self.kind == "rest" and self.sounding_midi is not None:
            raise ValueError(f"rest event {self.id} cannot have a pitch")
        return self


class Part(Strict):
    id: str
    name: str
    role: Literal["melody", "accompaniment", "other"]
    origin: Origin
    note: str = ""


class KeyValue(Strict):
    tonic: str  # spelled pitch class, e.g. "C", "F#", "Bb"
    mode: Literal["major", "minor"]


class ChordValue(Strict):
    symbol: str
    root: str  # spelled pitch class, e.g. "G", "F#", "Bb"
    quality: Literal[
        "major", "minor", "dominant_seventh", "minor_seventh", "major_seventh",
        "diminished", "half_diminished_seventh", "augmented",
    ]


class ContextRegion(Strict):
    id: str
    kind: Literal["key", "chord", "meter", "tempo"]
    span: Span
    # Explicit unknown state: value None means "not known", never a default.
    value: Optional[dict[str, Any]] = None
    origin: Origin
    review_status: ReviewStatus = "unreviewed"
    supplied_by: str = ""
    realized_event_ids: list[str] = Field(default_factory=list)
    alternatives: list[dict[str, Any]] = Field(default_factory=list)
    history: list[dict[str, Any]] = Field(default_factory=list)


class MeasureMapEntry(Strict):
    label: str
    span: Span


class Source(Strict):
    id: str
    kind: Literal[
        "synthetic_fixture", "orchestral_score", "piano_reduction", "lead_sheet",
        "manual_entry", "midi_performance", "recording", "other",
    ]
    title: str
    composer_attribution: str
    arrangement_notes: str = ""
    source_format: str
    provenance: str
    content_hash: str
    selected_part: str = ""
    selected_span: Optional[Span] = None
    modifications: list[str] = Field(default_factory=list)
    # usage.redistribution: "allowed" | "not_allowed" | "unknown". Only
    # "allowed" may be committed to the public repo or published.
    usage: dict[str, str] = Field(default_factory=dict)
    catalog_id: str = ""
    selected_measures: str = ""


class Phrase(Strict):
    id: str
    label: str
    span: Span
    boundary_origin: Origin
    links: list[dict[str, str]] = Field(default_factory=list)


class Relation(Strict):
    type: Literal["continues", "repeats", "answers", "develops", "contrasts_with", "returns_to", "transforms"]
    target_phrase_id: str
    feature: str = ""  # what grew / what returns, when relevant


class AlternativeReading(Strict):
    id: str
    label: str
    description: str
    suggested_clause_text: str = ""
    origin: Origin


class Interpretation(Strict):
    id: str
    phrase_id: str
    label: str
    description: str
    observation_ids: list[str]
    relations: list[Relation] = Field(default_factory=list)
    origin: Origin
    review_status: ReviewStatus = "unreviewed"
    alternative_readings: list[AlternativeReading] = Field(default_factory=list)
    # Fingerprints of the supporting observations when the interpretation was
    # authored or last reviewed. A mismatch on re-analysis => needs review.
    evidence_snapshot: dict[str, str] = Field(default_factory=dict)
    snapshot_revision: int = 0


class ClauseRevision(Strict):
    text: str
    origin: Origin
    revision: int
    note: str = ""


class Clause(Strict):
    id: str
    text: str
    interpretation_ids: list[str]
    refers_back_to: list[str] = Field(default_factory=list)
    origin: Origin
    history: list[ClauseRevision] = Field(default_factory=list)


class Narrative(Strict):
    id: str
    title: str
    mode: Literal["musical_metaphor", "structural_explanation"]
    origin: Origin
    clauses: list[Clause]


class VariationRequest(Strict):
    schema_version: str = "0.1"
    operation: Literal["replace_harmony", "transpose"]
    source_project_id: str
    source_revision: int
    source_version_id: str
    span_q: Span
    replacement: dict[str, str]
    preserve: list[str]


class VariationRecord(Strict):
    request: VariationRequest
    method: str
    method_version: str
    changed_context_ids: list[str]
    removed_event_ids: list[str]
    added_event_ids: list[str]
    unchanged_event_ids_count: int
    constraint_results: list[dict[str, Any]]


class MusicalVersion(Strict):
    """One musical state of the passage (A = original, B = a derived variant).

    Each version carries its own annotations, so a variant's reading can be
    revised without touching the original's.
    """

    id: str
    label: str
    parent_id: Optional[str] = None
    created_at_revision: int
    variation: Optional[VariationRecord] = None
    events: list[Event]
    contexts: list[ContextRegion]
    phrases: list[Phrase]
    interpretations: list[Interpretation]
    narratives: list[Narrative]
    active_narrative_id: Optional[str] = None


class Passage(Strict):
    length_q: str
    meter: dict[str, int]
    tempo_qpm: float
    measure_map: list[MeasureMapEntry]
    voicings: dict[str, dict[str, Any]] = Field(default_factory=dict)


class Project(Strict):
    schema_version: str
    project_id: str
    revision: int
    title: str
    subtitle: str = ""
    sources: list[Source]
    parts: list[Part]
    passage: Passage
    versions: list[MusicalVersion]
    active_version_id: str
    notes: list[str] = Field(default_factory=list)

    def version(self, version_id: str) -> MusicalVersion:
        for v in self.versions:
            if v.id == version_id:
                return v
        raise KeyError(version_id)
