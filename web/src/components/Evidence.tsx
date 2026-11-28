import type { AnalysisT, ComparisonT, ObservationT, VersionT } from "../types";
import { ENDING_LABEL, humanize, ORIGIN_LABEL, REL_LABEL, positionLabel } from "../labels";
import { q } from "../audio/player";

interface Props {
  version: VersionT;
  analysis: AnalysisT;
  comparison: ComparisonT | null;
  phraseId: string;
  showDegrees: boolean;
  showSolfege: boolean;
  highlightObsId: string | null;
  setHighlightObs: (id: string | null) => void;
  busy: boolean;
  onOps: (ops: Record<string, unknown>[]) => Promise<void>;
  onUseSuggestion: (clauseId: string, text: string) => void;
  measureMap: { label: string; span: { start: string; end: string } }[];
}

const RELEVANT = new Set(["segment_comparison", "chord_outline", "phrase_register", "phrase_ending", "harmony_motion",
  "non_chord_tone_candidate", "degree7_continuation", "register_extreme"]);

export function Evidence(p: Props) {
  const phrase = p.version.phrases.find((x) => x.id === p.phraseId);
  if (!phrase) return null;
  const idx = [...p.version.phrases].sort((a, b) => q(a.span.start) - q(b.span.start)).findIndex((x) => x.id === phrase.id);
  const noteIds = new Set(p.analysis.phrase_notes[phrase.id] ?? []);
  const rows = p.analysis.note_table.filter((n) => noteIds.has(n.event_id));
  const interp = p.version.interpretations.find((i) => i.phrase_id === phrase.id);
  const st = interp ? p.analysis.interpretation_status[interp.id] : null;
  const cited = new Set(interp?.observation_ids ?? []);
  const proposal = p.analysis.proposals.find((x) => x.phrase_id === phrase.id);
  const narr = p.version.narratives.find((n) => n.id === p.version.active_narrative_id) ?? p.version.narratives[0];
  const clauses = narr?.clauses.filter((c) => interp && c.interpretation_ids.includes(interp.id)) ?? [];
  const phraseLabel = (id: string) => p.version.phrases.find((x) => x.id === id)?.label ?? id;
  const diffs = new Map((p.comparison?.observations_changed ?? []).map((d) => [d.id, d]));

  const obs = p.analysis.observations.filter((o) => {
    if (cited.has(o.id)) return true;
    if (!RELEVANT.has(o.type)) return false;
    if (o.type === "segment_comparison" && o.value.classification === "different") return false;
    if (o.type === "segment_comparison" && ["rhythm_match"].includes(o.value.classification)) return false;
    if (o.phrase_ids.length) return o.phrase_ids.includes(phrase.id) && (o.type !== "segment_comparison" || o.phrase_ids[1] === phrase.id);
    if (o.type === "segment_comparison") {
      // bar comparisons whose later bar lies in this phrase
      const later = o.evidence_event_ids[o.evidence_event_ids.length - 1];
      return noteIds.has(later) && !noteIds.has(o.evidence_event_ids[0]);
    }
    return o.evidence_event_ids.some((e) => noteIds.has(e));
  });
  obs.sort((a, b) => Number(cited.has(b.id)) - Number(cited.has(a.id)));

  const ObsItem = ({ o }: { o: ObservationT }) => {
    const diff = diffs.get(o.id);
    const changed = st?.changed_observation_ids.includes(o.id);
    return (
      <li className={`obs ${p.highlightObsId === o.id ? "hl" : ""} ${changed ? "changed" : ""}`} data-obs-id={o.id}
        onMouseEnter={() => p.setHighlightObs(o.id)} onMouseLeave={() => p.setHighlightObs(null)}
        onFocus={() => p.setHighlightObs(o.id)} onBlur={() => p.setHighlightObs(null)} tabIndex={0}>
        <span className={`badge o-${o.origin}`}>{ORIGIN_LABEL[o.origin]}</span>
        {cited.has(o.id) && <span className="badge cited">cited</span>}
        {changed && <span className="badge warn">changed</span>}
        <span className="obs-text">{o.summary}</span>
        {changed && diff && p.version.id === p.comparison?.b && (
          <span className="obs-diff">Version A: {diff.before}</span>
        )}
        <details className="obs-detail">
          <summary>method</summary>
          <code>{o.id}</code> · {o.method} v{o.method_version} · events {o.evidence_event_ids.join(", ")}
          {o.context_ids.length > 0 && <> · context {o.context_ids.join(", ")}</>}
        </details>
      </li>
    );
  };

  return (
    <section className="panel evidence" aria-labelledby="ev-h" data-testid="evidence">
      <div className="panel-head">
        <h2 id="ev-h">Why? — Phrase {idx + 1}: {phrase.label}</h2>
        <span className={`badge o-${phrase.boundary_origin}`}>
          boundary: {phrase.boundary_origin === "fixture_defined" ? "manually seeded" : ORIGIN_LABEL[phrase.boundary_origin]}
        </span>
      </div>

      <h3>What happens <span className="sub">computed from the notes and the supplied chords/key</span></h3>
      <table className="notes">
        <thead>
          <tr><th>Note</th><th>Where</th><th>Length</th>{p.showDegrees && <th>Degree</th>}{p.showSolfege && <th>Solfège</th>}<th>Supplied chord</th></tr>
        </thead>
        <tbody>
          {rows.map((n) => (
            <tr key={n.event_id} className={p.highlightObsId && p.analysis.observations.find((o) => o.id === p.highlightObsId)?.evidence_event_ids.includes(n.event_id) ? "hl" : ""}>
              <td><b>{n.name}</b></td>
              <td>{positionLabel(q(n.onset_q), p.measureMap)}</td>
              <td>{n.duration_q} q</td>
              {p.showDegrees && <td>{n.degree ?? "—"}</td>}
              {p.showSolfege && <td>{n.solfege ?? "—"}</td>}
              <td>{n.chords.map((c) => (
                <span key={c.chord_id} className={c.in_chord ? "" : "outside-txt"}>
                  {c.symbol}: {c.position}{c.in_chord ? "" : " (outside chord)"}{" "}
                </span>
              ))}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <ul className="obs-list">{obs.map((o) => <ObsItem key={o.id} o={o} />)}</ul>
      {p.analysis.unavailable.map((u) => <p key={u.analysis} className="unavailable">Unavailable: {u.reason}</p>)}

      <h3>Why this reading <span className="sub">interpretation — a proposal, not a fact</span></h3>
      {interp ? (
        <div className={`interp ${st?.status === "needs_review" ? "stale" : ""}`} data-testid="interpretation" data-status={st?.status}>
          <div className="row">
            <b>{humanize(interp.label)}</b>
            <span className={`badge o-${interp.origin}`}>{ORIGIN_LABEL[interp.origin] ?? interp.origin}</span>
            {st?.status === "needs_review"
              ? <span className="badge warn" data-testid="needs-review">needs review — supporting evidence changed</span>
              : <span className="badge ok">evidence unchanged since {interp.review_status === "reviewed" ? `your review (r${interp.snapshot_revision})` : "authored"}</span>}
          </div>
          <p>{interp.description}</p>
          {interp.relations.length > 0 && (
            <ul className="rels">{interp.relations.map((r, i) => (
              <li key={i}><b>{REL_LABEL[r.type] ?? r.type}</b> {phraseLabel(r.target_phrase_id)}{r.feature ? ` — ${r.feature}` : ""}</li>
            ))}</ul>
          )}
          {st?.status === "needs_review" && (
            <div className="review-box">
              <p>Changed: {st.changed_observation_ids.map((id) => <code key={id}>{id}</code>)}{st.missing_observation_ids.map((id) => <code key={id}>{id} (missing)</code>)}</p>
              {interp.alternative_readings.filter((a) => a.suggested_clause_text).map((a) => (
                <div key={a.id} className="alt" data-testid="alternative">
                  <p><b>Offered alternative — {humanize(a.label)}</b> <span className={`badge o-${a.origin}`}>{ORIGIN_LABEL[a.origin]}</span><br />
                    {a.description}<br /><i>“{a.suggested_clause_text}”</i></p>
                  {clauses.map((c) => (
                    <button key={c.id} disabled={p.busy} onClick={() => p.onUseSuggestion(c.id, a.suggested_clause_text)}>
                      Put this wording in the editor
                    </button>
                  ))}
                </div>
              ))}
              <button disabled={p.busy} onClick={() => p.onOps([{ op: "mark_reviewed", interpretation_id: interp.id }])}>
                I reviewed it — keep this interpretation
              </button>
            </div>
          )}
          {interp.alternative_readings.filter((a) => !a.suggested_clause_text).map((a) => (
            <p key={a.id} className="hint">Alternative: {a.description}</p>
          ))}
        </div>
      ) : <p className="hint">No interpretation is linked to this phrase.</p>}

      {proposal && (
        <details className="proposal" open={st?.status === "needs_review"}>
          <summary>Rule-based proposal: <b data-testid="ending-proposal">{ENDING_LABEL[proposal.ending_proposal]}</b> <span className="badge o-heuristic_proposal">rule-based candidate</span></summary>
          <table className="trace"><tbody>
            {proposal.ending_rule_trace.map((t) => (
              <tr key={t.condition}><td>{t.passed ? "✓" : "✗"}</td><td>{t.condition}</td><td>{String(t.value ?? "—")}</td></tr>
            ))}
          </tbody></table>
          {proposal.relations.length > 0 && <ul className="rels">{proposal.relations.map((r, i) => (
            <li key={i}><b>{REL_LABEL[r.type]}</b> {phraseLabel(r.target_phrase_id)} — {r.feature}</li>
          ))}</ul>}
        </details>
      )}

      <h3>One way to hear it <span className="sub">metaphor linked to this phrase</span></h3>
      {clauses.map((c) => (
        <div key={c.id} className="clause-card">
          <p className="clause-quote">“{c.text}”</p>
          <span className={`badge o-${c.origin}`}>{ORIGIN_LABEL[c.origin] ?? c.origin}</span>
          {c.refers_back_to.length > 0 && <span className="hint"> continues from clause {c.refers_back_to.join(", ")}</span>}
          {c.history.length > 1 && (
            <details><summary>wording history ({c.history.length})</summary>
              <ol>{c.history.map((h, i) => <li key={i}>r{h.revision} · {ORIGIN_LABEL[h.origin] ?? h.origin}: “{h.text}”</li>)}</ol>
            </details>
          )}
        </div>
      ))}
    </section>
  );
}
