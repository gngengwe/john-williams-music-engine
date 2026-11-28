import { useEffect, useMemo, useState } from "react";
import type { AnalysisT, ComparisonT, ProjectT } from "../types";
import { ENDING_LABEL, humanize } from "../labels";

interface Props {
  project: ProjectT;
  baseAnalysis: AnalysisT;          // analysis of version A (source of the edit)
  comparison: ComparisonT | null;
  listenVersionId: string;
  setListenVersion: (id: string) => void;
  onCreate: (span: { start: string; end: string }, symbol: string) => Promise<void>;
  onPlayEnding: (versionId: string) => void;
  busy: boolean;
  fixedOffer?: { chordId: string; symbol: string };   // hosted demo: the one precomputed variation
}

const ROWS: [string, string][] = [
  ["final_melody_pitch", "Final melody pitch"],
  ["key_relative_degree", "Key-relative degree"],
  ["relation_to_final_chord", "Relation to final chord"],
  ["harmonic_ending", "Harmonic ending (labels)"],
  ["rule_based_ending_proposal", "Rule-based ending proposal"],
];
const COMMON = ["C", "Cm", "C7", "D", "Dm", "D7", "Dm7", "E", "Em", "E7", "F", "Fm", "G", "Gm", "G7", "A", "Am", "A7", "Bb", "B7", "Bdim"];

export function Compare(p: Props) {
  const c = p.comparison;
  const chords = p.baseAnalysis.chords.filter((x) => x.symbol);
  const passageSymbols = useMemo(() => Array.from(new Set(chords.map((x) => x.symbol!))), [chords]);
  const last = chords[chords.length - 1];
  // Default offer: the last chord region, replaced by a seventh chord used elsewhere in the passage.
  const defaultSymbol = (regionSymbol?: string | null) =>
    passageSymbols.find((s) => s !== regionSymbol && s.endsWith("7") && !s.endsWith("m7"))
    ?? passageSymbols.find((s) => s !== regionSymbol) ?? "G7";
  const [regionId, setRegionId] = useState(p.fixedOffer?.chordId ?? last?.id ?? "");
  const region = chords.find((x) => x.id === regionId) ?? last;
  const [symbol, setSymbol] = useState(p.fixedOffer?.symbol ?? defaultSymbol(last?.symbol));
  useEffect(() => {
    setRegionId(p.fixedOffer?.chordId ?? last?.id ?? "");
    setSymbol(p.fixedOffer?.symbol ?? defaultSymbol(last?.symbol));
  }, [p.project.project_id]); // eslint-disable-line react-hooks/exhaustive-deps
  const variant = c ? p.project.versions.find((v) => v.id === c.b) : null;
  const req = c?.variation?.request;

  return (
    <section className="panel compare" aria-labelledby="cmp-h" data-testid="compare">
      <div className="panel-head">
        <h2 id="cmp-h">Compare and change</h2>
        {p.project.versions.length > 1 && (
          <div className="seg" role="group" aria-label="Listening version">
            {p.project.versions.map((v) => (
              <button key={v.id} className={p.listenVersionId === v.id ? "on" : ""} data-version={v.id}
                aria-pressed={p.listenVersionId === v.id} onClick={() => p.setListenVersion(v.id)} title={v.label}>
                {v.label.split(" — ")[0]} · {v.label.split(" — ")[1] ?? ""}
              </button>
            ))}
          </div>
        )}
      </div>

      {!c || !p.fixedOffer ? (
        <div className="offer">
          <p><b>One musical edit:</b> replace the harmony of one chord region. Melody, tempo, meter and phrase boundaries are
            preserved and checked; the accompaniment is re-voiced so the change is audible.</p>
          {region ? (
            <div className="row">
              <label>Region{" "}
                <select value={region.id} disabled={!!p.fixedOffer || p.busy} onChange={(e) => {
                  setRegionId(e.target.value);
                  setSymbol(defaultSymbol(chords.find((x) => x.id === e.target.value)?.symbol));
                }} data-testid="variation-region">
                  {chords.map((x) => <option key={x.id} value={x.id}>{x.id.replace("chord-", "bar ")} · {x.symbol} ({x.roman ?? "?"})</option>)}
                </select>
              </label>
              <label>→{" "}
                <input list="chord-symbols" value={symbol} disabled={!!p.fixedOffer || p.busy} size={6}
                  onChange={(e) => setSymbol(e.target.value.trim())} aria-label="Replacement chord symbol" data-testid="variation-symbol" />
                <datalist id="chord-symbols">{Array.from(new Set([...passageSymbols, ...COMMON])).map((s) => <option key={s} value={s} />)}</datalist>
              </label>
              <button className="primary" disabled={p.busy || !symbol || symbol === region.symbol} data-testid="create-b"
                onClick={() => p.onCreate(region.span, symbol)}>
                Create version {String.fromCharCode(65 + p.project.versions.length)}
              </button>
            </div>
          ) : <p className="hint">This passage has no known chord regions, so a harmony edit is not available.</p>}
          {p.fixedOffer && <p className="hint">The hosted demo includes one precomputed edit; any region and chord work in the local workbench.</p>}
        </div>
      ) : null}

      {c && variant && (
        <>
          <p className="hint">Changed variable: harmony at q {req?.span_q?.start}–{req?.span_q?.end} only
            ({c.changed_contexts.map((x) => `${x.before?.symbol} → ${x.after?.symbol}`).join(", ")}). Switching version keeps your playback position.</p>
          <div className="row">
            <button onClick={() => p.onPlayEnding(c.a)}>▶ Last phrase in A</button>
            <button onClick={() => p.onPlayEnding(c.b)}>▶ Last phrase in {c.b}</button>
          </div>
          <table className="cmp" data-testid="ending-table">
            <thead><tr><th></th><th>A</th><th>{variant.label}</th></tr></thead>
            <tbody>
              {ROWS.map(([k, label]) => {
                const a = c.ending_table.a[k], b = c.ending_table.b[k];
                const fmt = (v: string) => (k === "rule_based_ending_proposal" ? ENDING_LABEL[v] ?? v : v);
                return (
                  <tr key={k} className={a !== b ? "diff" : ""}>
                    <th>{label}</th><td>{fmt(a)}</td><td>{fmt(b)}{a !== b ? " ◀" : ""}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
          <ul className="checks">
            <li className={c.melody_identical ? "ok" : "bad"}>{c.melody_identical ? "✓" : "✗"} Melody identical in A and {c.b} ({c.melody_event_count} events)</li>
            <li>Accompaniment events replaced: {c.accompaniment_removed.join(", ")} → {c.accompaniment_added.join(", ")}</li>
            {(c.variation?.constraint_results ?? []).map((r: any) => (
              <li key={r.constraint} className={r.passed ? "ok" : "bad"}>{r.passed ? "✓" : "✗"} {r.constraint}</li>
            ))}
          </ul>
          <h3>What the analysis changed</h3>
          <ul className="obs-list" data-testid="changed-obs">
            {c.observations_changed.map((o) => (
              <li key={o.id} className="obs changed"><code>{o.id}</code><br />A: {o.before}<br />{c.b}: {o.after}</li>
            ))}
            {c.observations_added.map((o) => <li key={o.id} className="obs"><b>new in {c.b}:</b> {o.summary}</li>)}
            {c.observations_removed.map((o) => <li key={o.id} className="obs"><b>gone in {c.b}:</b> {o.summary}</li>)}
          </ul>
          <p className="hint">Unchanged: {c.observations_unchanged_count} observations ({Object.entries(c.observations_unchanged_by_type)
            .map(([t, n]) => `${n} ${humanize(t)}`).join(", ")}).</p>
          <p>Interpretations needing review in {c.b}: <b>{c.interpretations_needing_review_in_b.join(", ") || "none"}</b>.
            {" "}The comparison shows a change in the musical support for a reading, not proof of a universal emotional response.</p>
        </>
      )}
    </section>
  );
}
