// Plain-language labels. Display only — no musical computation here.

export const ORIGIN_LABEL: Record<string, string> = {
  computed: "computed",
  heuristic_proposal: "rule-based candidate",
  handoff_authored: "authored demo (handoff)",
  user_authored: "your edit",
  user_supplied: "your correction",
  fixture_defined: "fixture-defined",
  variation_operation: "variation",
  computed_default_voicing: "default voicing",
  human_interpretation: "human interpretation",
  source_notated: "from source",
};

export const humanize = (s: string) => s.replace(/_/g, " ");

export const ENDING_LABEL: Record<string, string> = {
  arrival_supported: "arrival supported",
  partial_arrival: "partial arrival",
  open_ending: "open ending",
  continuing: "continuing",
  unknown: "unknown (context missing)",
};

export const REL_LABEL: Record<string, string> = {
  repeats: "repeats",
  returns_to: "returns to",
  answers: "answers",
  develops: "develops",
  transforms: "transforms",
  continues: "continues",
  contrasts_with: "contrasts with",
};

export function positionLabel(qpos: number, beatsPerBar = 4): string {
  const bar = Math.floor(qpos / beatsPerBar) + 1;
  const beat = (qpos % beatsPerBar) + 1;
  return `bar ${bar}, beat ${Math.floor(beat * 100) / 100}`;
}
