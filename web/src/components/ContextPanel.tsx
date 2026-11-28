import { useEffect, useState } from "react";
import type { AnalysisT, VersionT } from "../types";
import { positionLabel } from "../labels";
import { q } from "../audio/player";

interface Props {
  version: VersionT;
  analysis: AnalysisT;
  busy: boolean;
  onOps: (ops: Record<string, unknown>[]) => Promise<void>;
  localOnly?: boolean;
  measureMap: { label: string; span: { start: string; end: string } }[];
}

const TONICS = ["C", "G", "D", "A", "E", "B", "F#", "F", "Bb", "Eb", "Ab", "Db"];

export function ContextPanel(p: Props) {
  const phrases = [...p.version.phrases].sort((a, b) => q(a.span.start) - q(b.span.start));
  const current = phrases.slice(1).map((ph) => ph.span.start);
  const [bounds, setBounds] = useState<string[]>(current);
  useEffect(() => setBounds(current), [current.join(",")]); // eslint-disable-line react-hooks/exhaustive-deps

  const key = p.version.contexts.find((c) => c.kind === "key");
  const [tonic, setTonic] = useState<string>(key?.value?.tonic ?? "unknown");
  const [mode, setMode] = useState<string>(key?.value?.mode ?? "major");
  useEffect(() => {
    setTonic(key?.value?.tonic ?? "unknown");
    setMode(key?.value?.mode ?? "major");
  }, [key?.value?.tonic, key?.value?.mode]);

  // Candidate boundaries: melody note onsets strictly between neighbours.
  const onsets = Array.from(new Set(p.analysis.note_table.map((n) => n.onset_q))).sort((a, b) => q(a) - q(b));
  const options = (i: number) => {
    const lo = i === 0 ? q(phrases[0].span.start) : q(bounds[i - 1]);
    const hi = i === bounds.length - 1 ? q(phrases[phrases.length - 1].span.end) : q(bounds[i + 1]);
    return onsets.filter((o) => q(o) > lo && q(o) < hi);
  };
  const dirty = bounds.join(",") !== current.join(",");

  return (
    <section className="panel context" aria-labelledby="ctx-h">
      <h2 id="ctx-h">Context and segmentation</h2>
      {p.localOnly && <p className="hint">Viewing only in the hosted demo: these edits need re-analysis by the local engine.</p>}
      <fieldset disabled={p.localOnly} className="plain">
      <div className="ctx-grid">
        <div>
          <h3>Phrase boundaries</h3>
          <p className="hint">{phrases.every((x) => x.boundary_origin === "fixture_defined") ? "Seeded by the fixture" :
            phrases.some((x) => x.boundary_origin === "heuristic_proposal") ? "Proposed by a simple rule (long notes and rests)" : "Edited by you"}
            ; edit to re-segment. Phrase observations are recomputed and dependent interpretations flagged.
            {phrases.length < 2 && " This passage has a single phrase; adding or removing phrases is not supported yet."}</p>
          {bounds.map((b, i) => (
            <label key={i} className="bound">
              P{i + 1} | P{i + 2} at{" "}
              <select value={b} data-boundary={i} disabled={p.busy}
                onChange={(e) => setBounds(bounds.map((x, j) => (j === i ? e.target.value : x)))}>
                {options(i).map((o) => <option key={o} value={o}>{positionLabel(q(o), p.measureMap)} (q {o})</option>)}
              </select>
            </label>
          ))}
          <div className="row">
            <button disabled={!dirty || p.busy} className={dirty ? "primary" : ""} data-testid="apply-bounds"
              onClick={() => p.onOps([{ op: "set_phrase_boundaries", boundaries: bounds }])}>Apply boundaries</button>
            {dirty && <button onClick={() => setBounds(current)}>Undo</button>}
          </div>
        </div>
        <div>
          <h3>Declared key</h3>
          <p className="hint">Currently: <b>{key?.value ? `${key.value.tonic} ${key.value.mode}` : "unknown"}</b> ({key?.origin === "fixture_defined" ? "declared by the fixture, not inferred" : "your correction"}).
            A correction changes scale degrees and Roman-numeral labels, not the audio.</p>
          <div className="row">
            <select value={tonic} onChange={(e) => setTonic(e.target.value)} aria-label="Key tonic" disabled={p.busy}>
              {TONICS.map((t) => <option key={t} value={t}>{t}</option>)}
              <option value="unknown">unknown</option>
            </select>
            <select value={mode} onChange={(e) => setMode(e.target.value)} aria-label="Key mode" disabled={p.busy || tonic === "unknown"}>
              <option value="major">major</option><option value="minor">minor</option>
            </select>
            <button disabled={p.busy} onClick={() => p.onOps([tonic === "unknown" ? { op: "set_key", unknown: true } : { op: "set_key", tonic, mode }])}>
              Apply key correction
            </button>
          </div>
          {(key?.alternatives?.length ?? 0) > 0 && (
            <div className="key-alts" data-testid="key-alternatives">
              <p className="hint">Rule-based key proposals from the notes ({key!.alternatives[0].method}). Not applied unless you choose one:</p>
              {key!.alternatives.map((a: any) => (
                <button key={`${a.tonic}-${a.mode}`} disabled={p.busy}
                  onClick={() => p.onOps([{ op: "set_key", tonic: a.tonic, mode: a.mode }])}>
                  {a.tonic} {a.mode} <span className="hint">({a.score})</span>
                </button>
              ))}
            </div>
          )}
        </div>
      </div>
      </fieldset>
    </section>
  );
}
