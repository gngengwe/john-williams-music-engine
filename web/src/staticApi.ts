// Static-hosting adapter (Cloudflare Pages build, `npm run build:static`).
//
// There is no Python engine on the host. All musical facts come from
// snapshot.json, precomputed by `python -m engine snapshot`. This adapter only
// does bookkeeping the engine would also do without re-analysis: clause
// wording, readings, review marks, version selection. Everything is saved in
// this browser's localStorage. Edits that require re-analysis are refused with
// a clear message.
import type { PayloadT } from "./types";
import { ApiError } from "./apiError";

const KEY = "jwme-static-v1";
type Stored = { base: "initial" | "with_b"; payload: PayloadT; stamp?: string };
let snapshot: { initial: PayloadT; with_b: PayloadT; generated_at: string } | null = null;

async function snap() {
  if (!snapshot) {
    const r = await fetch(`${import.meta.env.BASE_URL}snapshot.json`);
    if (!r.ok) throw new ApiError(r.status, "snapshot", "could not load snapshot.json");
    snapshot = await r.json();
  }
  return snapshot!;
}
const clone = <T,>(x: T): T => JSON.parse(JSON.stringify(x));

async function current(): Promise<Stored> {
  const s = await snap();
  const raw = localStorage.getItem(KEY);
  if (raw) {
    try { return JSON.parse(raw); } catch { /* fall through */ }
  }
  return { base: "initial", payload: clone(s.initial), stamp: s.generated_at };
}

/** True when this browser's saved edits were made against an older demo build. */
export async function staticSnapshotOutdated(): Promise<boolean> {
  const raw = localStorage.getItem(KEY);
  if (!raw) return false;
  try { return JSON.parse(raw).stamp !== (await snap()).generated_at; } catch { return true; }
}

function save(s: Stored, kind: string, summary: string): PayloadT {
  const p = s.payload;
  p.project.revision += 1;
  p.history.push({ revision: p.project.revision, at: new Date().toISOString(), kind, summary: `${summary} (this browser)` });
  localStorage.setItem(KEY, JSON.stringify(s));
  return clone(p);
}

function guard(s: Stored, base: number) {
  if (s.payload.project.revision !== base) throw new ApiError(409, "base_revision", "changed in another tab");
}

const NEEDS_ENGINE = "This edit needs re-analysis by the local Python engine. Run the workbench locally (see README) to re-segment phrases or correct the key.";

export const staticApi = {
  isStatic: true,
  list: async () => [{ project_id: "synthetic-demo-01", title: "Synthetic eight-bar demonstration", revision: 0 }],
  load: async (_pid?: string) => clone((await current()).payload),

  edits: async (_pid: string, base: number, versionId: string, ops: Record<string, any>[]) => {
    const s = await current();
    guard(s, base);
    const p = s.payload;
    const v = p.project.versions.find((x) => x.id === versionId);
    if (!v) throw new ApiError(404, "version_id", versionId);
    const rev = p.project.revision + 1;
    const done: string[] = [];
    for (const op of ops) {
      const narr = () => {
        const n = v.narratives.find((x) => x.id === op.narrative_id);
        if (!n) throw new ApiError(422, "narrative_id", "unknown narrative");
        return n;
      };
      if (op.op === "edit_clause") {
        const c = narr().clauses.find((x) => x.id === op.clause_id);
        const text = String(op.text ?? "").trim();
        if (!c) throw new ApiError(422, "clause_id", "unknown clause");
        if (!text) throw new ApiError(422, "text", "clause text cannot be empty");
        if (text !== c.text) {
          c.history.push({ text, origin: "user_authored", revision: rev, note: "" });
          c.text = text; c.origin = "user_authored"; done.push(`edited clause ${c.id}`);
        }
      } else if (op.op === "add_narrative") {
        const src = v.narratives.find((x) => x.id === op.from_narrative_id)!;
        let i = 1;
        while (v.narratives.some((x) => x.id === `reading-user-${i}`)) i++;
        const id = `reading-user-${i}`;
        v.narratives.push({ id, title: op.title || "My reading", mode: "musical_metaphor", origin: "user_authored",
          clauses: src.clauses.map((c) => ({ ...clone(c), origin: "user_authored",
            history: [{ text: c.text, origin: "user_authored", revision: rev, note: `copied from ${src.id}` }] })) });
        v.active_narrative_id = id; done.push(`added reading ${id}`);
      } else if (op.op === "set_active_narrative") {
        narr(); v.active_narrative_id = op.narrative_id; done.push("active reading changed");
      } else if (op.op === "mark_reviewed") {
        const it = v.interpretations.find((x) => x.id === op.interpretation_id);
        const st = p.analyses[v.id].interpretation_status[op.interpretation_id];
        if (!it || !st) throw new ApiError(422, "interpretation_id", "unknown interpretation");
        // Same rule as the engine: snapshot the current fingerprints of the cited observations.
        it.review_status = "reviewed"; it.snapshot_revision = rev;
        Object.assign(st, { status: "current", changed_observation_ids: [], missing_observation_ids: [],
          review_status: "reviewed", snapshot_revision: rev });
        if (p.comparisons[v.id]) p.comparisons[v.id].interpretations_needing_review_in_b =
          p.comparisons[v.id].interpretations_needing_review_in_b.filter((x) => x !== it.id);
        done.push(`reviewed ${it.id}`);
      } else if (op.op === "set_active_version") {
        p.project.active_version_id = op.target_version_id; done.push("active version changed");
      } else {
        throw new ApiError(422, "op", NEEDS_ENGINE);
      }
    }
    if (!done.length) return clone(p);
    return save(s, "edit", `[${versionId}] ${done.join("; ")}`);
  },

  replaceHarmony: async (_pid: string, base: number, sourceVersionId: string, span: { start: string; end: string }, symbol: string) => {
    const s = await current();
    guard(s, base);
    if (sourceVersionId !== "A" || span.start !== "28" || span.end !== "32" || symbol !== "G7")
      throw new ApiError(422, "replacement", "The hosted demo includes only the precomputed C → G7 final-chord variation.");
    if (s.base === "with_b") throw new ApiError(422, "versions", "Version B already exists.");
    // Carry the visitor's version-A annotations over to the precomputed A+B payload.
    const next = clone((await snap()).with_b);
    const a = s.payload.project.versions[0];
    const nextA = next.project.versions[0];
    nextA.narratives = a.narratives; nextA.active_narrative_id = a.active_narrative_id;
    nextA.interpretations = a.interpretations;
    next.analyses.A.interpretation_status = s.payload.analyses.A.interpretation_status;
    next.project.versions[1].narratives = clone(a.narratives);
    next.project.versions[1].active_narrative_id = a.active_narrative_id;
    next.project.revision = s.payload.project.revision;
    next.history = s.payload.history;
    return save({ base: "with_b", payload: next, stamp: s.stamp }, "variation", "replace_harmony 28–32 → G7 as version B (precomputed by the engine)");
  },

  revert: async () => { throw new ApiError(422, "revert", "Revision restore is available in the local engine. Use Reset to start over."); },
  reset: async () => {
    localStorage.removeItem(KEY);
    return clone((await snap()).initial);
  },
  exportUrl: () => "",
  exportXmlUrl: () => "",
  inspectImport: async () => { throw new ApiError(422, "import", "Import needs the local engine."); },
  doImport: async () => { throw new ApiError(422, "import", "Import needs the local engine."); },
  catalog: async () => { throw new ApiError(422, "catalog", "The catalog needs the local engine."); },
  buildTarget: async () => { throw new ApiError(422, "catalog", "Needs the local engine."); },
  profiles: async () => { throw new ApiError(422, "profiles", "Needs the local engine."); },
};
