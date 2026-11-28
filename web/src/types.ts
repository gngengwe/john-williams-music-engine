// Mirrors engine/models.py (schema 0.1) and the analysis payload.
// The browser never computes harmonic facts; it displays what the engine returns.

export type Span = { start: string; end: string };

export interface EventT {
  id: string;
  kind: "note" | "rest";
  part_id: string;
  onset_q: string;
  duration_q: string;
  sounding_midi: number | null;
  velocity: number;
  origin: string;
  tie_components?: { onset_q: string; duration_q: string; measure_label: string }[];
  source_locator?: { measure_label: string; offset_in_measure_q: string } | null;
}

export interface ContextT {
  id: string;
  kind: "key" | "chord" | "meter" | "tempo";
  span: Span;
  value: Record<string, any> | null;
  origin: string;
  supplied_by: string;
  realized_event_ids: string[];
  alternatives: Record<string, any>[];
  history: Record<string, any>[];
}

export interface PhraseT { id: string; label: string; span: Span; boundary_origin: string }

export interface RelationT { type: string; target_phrase_id: string; feature: string }

export interface AlternativeT {
  id: string; label: string; description: string; suggested_clause_text: string; origin: string;
}

export interface InterpretationT {
  id: string; phrase_id: string; label: string; description: string;
  observation_ids: string[]; relations: RelationT[]; origin: string;
  review_status: string; alternative_readings: AlternativeT[]; snapshot_revision: number;
}

export interface ClauseT {
  id: string; text: string; interpretation_ids: string[]; refers_back_to: string[]; origin: string;
  history: { text: string; origin: string; revision: number; note: string }[];
}

export interface NarrativeT { id: string; title: string; mode: string; origin: string; clauses: ClauseT[] }

export interface VersionT {
  id: string; label: string; parent_id: string | null; created_at_revision: number;
  variation: Record<string, any> | null;
  events: EventT[]; contexts: ContextT[]; phrases: PhraseT[];
  interpretations: InterpretationT[]; narratives: NarrativeT[]; active_narrative_id: string | null;
}

export interface ProjectT {
  schema_version: string; project_id: string; revision: number; title: string; subtitle: string;
  sources: Record<string, any>[];
  parts: { id: string; name: string; role: string; origin: string; note: string }[];
  passage: { length_q: string; meter: Record<string, number>; tempo_qpm: number;
    measure_map: { label: string; span: Span }[]; voicings: Record<string, any> };
  versions: VersionT[]; active_version_id: string; notes: string[];
}

export interface ObservationT {
  id: string; type: string; summary: string; value: Record<string, any>;
  evidence_event_ids: string[]; context_ids: string[]; phrase_ids: string[];
  method: string; method_version: string; origin: "computed" | "heuristic_proposal"; fingerprint: string;
}

export interface NoteRowT {
  event_id: string; name: string; midi: number; onset_q: string; duration_q: string; bar: string | null;
  degree: string | null; solfege: string | null;
  chords: { chord_id: string; symbol: string; position: string; in_chord: boolean; overlap: Span }[];
}

export interface ProposalT {
  phrase_id: string; phrase_label: string; ending_proposal: string;
  ending_rule_trace: { condition: string; value: any; passed: boolean }[];
  relations: (RelationT & { observation_ids: string[] })[];
  register_note: { text: string; observation_id: string } | null;
  origin: string; method: string;
}

export interface InterpStatusT {
  status: "current" | "needs_review"; changed_observation_ids: string[]; missing_observation_ids: string[];
  review_status: string; snapshot_revision: number;
}

export interface AnalysisT {
  version_id: string;
  observations: ObservationT[];
  unavailable: { analysis: string; reason: string }[];
  note_table: NoteRowT[];
  chords: { id: string; span: Span; symbol: string | null; roman: string | null; origin: string; realized_event_ids: string[] }[];
  phrase_notes: Record<string, string[]>;
  proposals: ProposalT[];
  structural_account: { origin: string; method: string; note: string;
    clauses: { id: string; phrase_id: string; text: string; observation_ids: string[] }[] };
  interpretation_status: Record<string, InterpStatusT>;
  validation: { ok: boolean; errors: { field: string; message: string }[]; warnings: { field: string; message: string }[] };
}

export interface ComparisonT {
  a: string; b: string; variation: Record<string, any> | null;
  melody_identical: boolean; melody_event_count: number;
  accompaniment_removed: string[]; accompaniment_added: string[];
  changed_contexts: { id: string; before: any; after: any }[];
  observations_changed: { id: string; type: string; before: string; after: string }[];
  observations_added: { id: string; summary: string }[];
  observations_removed: { id: string; summary: string }[];
  observations_unchanged_count: number;
  observations_unchanged_by_type: Record<string, number>;
  interpretations_needing_review_in_b: string[];
  ending_table: { a: Record<string, string>; b: Record<string, string> };
}

export interface PayloadT {
  engine_version: string;
  project: ProjectT;
  analyses: Record<string, AnalysisT>;
  comparisons: Record<string, ComparisonT>;
  history: { revision: number; at: string; kind: string; summary: string }[];
}
