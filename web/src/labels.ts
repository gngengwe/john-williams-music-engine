// Plain-language labels. Display only — no musical computation here.

export const ORIGIN_LABEL: Record<string, string> = {
  computed: "computed",
  heuristic_proposal: "rule-based candidate",
  handoff_authored: "authored demo (handoff)",
  assistant_authored: "authored by Claude (example)",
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

type MeasureMap = { label: string; span: { start: string; end: string } }[];
const qn = (x: string) => { const [n, d] = x.split("/"); return d ? Number(n) / Number(d) : Number(n); };

/** "bar 3, beat 2" from the passage's measure map (handles pickups and any meter).
 *  Beats are counted in quarter notes from the start of the bar. */
export function positionLabel(qpos: number, measureMap?: MeasureMap): string {
  if (measureMap && measureMap.length) {
    const m = measureMap.find((x) => qpos >= qn(x.span.start) - 1e-9 && qpos < qn(x.span.end) - 1e-9)
      ?? measureMap[measureMap.length - 1];
    const beat = qpos - qn(m.span.start) + 1;
    return `bar ${m.label}, beat ${Math.round(beat * 100) / 100}`;
  }
  const bar = Math.floor(qpos / 4) + 1;
  return `bar ${bar}, beat ${Math.round(((qpos % 4) + 1) * 100) / 100}`;
}
