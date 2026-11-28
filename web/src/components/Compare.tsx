import type { ComparisonT, ProjectT } from "../types";
import { ENDING_LABEL, humanize } from "../labels";

interface Props {
  project: ProjectT;
  comparison: ComparisonT | null;
  listenVersionId: string;
  setListenVersion: (id: string) => void;
  onCreateB: () => Promise<void>;
  onPlayEnding: (versionId: string) => void;
  busy: boolean;
}

const ROWS: [string, string][] = [
  ["final_melody_pitch", "Final melody pitch"],
  ["key_relative_degree", "Key-relative degree"],
  ["relation_to_final_chord", "Relation to final chord"],
  ["harmonic_ending", "Harmonic ending (labels)"],
  ["rule_based_ending_proposal", "Rule-based ending proposal"],
];

export function Compare(p: Props) {
  const c = p.comparison;
  return (
    <section className="panel compare" aria-labelledby="cmp-h" data-testid="compare">
      <div className="panel-head">
        <h2 id="cmp-h">Compare and change</h2>
        {c && (
          <div className="seg" role="group" aria-label="Listening version">
            {p.project.versions.map((v) => (
              <button key={v.id} className={p.listenVersionId === v.id ? "on" : ""} data-version={v.id}
                aria-pressed={p.listenVersionId === v.id} onClick={() => p.setListenVersion(v.id)}>
                {v.id === "A" ? "A · final C" : `${v.id} · final ${c.variation?.request?.replacement?.symbol ?? "?"}`}
              </button>
            ))}
          </div>
        )}
      </div>
      {!c ? (
        <>
          <p><b>One musical edit:</b> replace only the final chord (bar 8, q 28–32) <b>C → G7</b>, using the fixture's
            declared G7 voicing (G2–B2–D3–F3). Melody, tempo, meter and phrase boundaries are preserved and checked.</p>
          <button className="primary" disabled={p.busy} onClick={p.onCreateB} data-testid="create-b">Create version B (final chord G7)</button>
        </>
      ) : (
        <>
          <p className="hint">Changed variable: the bar-8 accompaniment only. Switching version keeps your playback position.</p>
          <div className="row">
            <button onClick={() => p.onPlayEnding(c.a)}>▶ Bars 7–8 in A</button>
            <button onClick={() => p.onPlayEnding(c.b)}>▶ Bars 7–8 in {c.b}</button>
          </div>
          <table className="cmp" data-testid="ending-table">
            <thead><tr><th></th><th>A: final C</th><th>{c.b}: final {c.variation?.request?.replacement?.symbol}</th></tr></thead>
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
