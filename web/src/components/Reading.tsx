import type { AnalysisT, NarrativeT, VersionT } from "../types";
import { ORIGIN_LABEL } from "../labels";

interface Props {
  version: VersionT;
  analysis: AnalysisT;
  mode: "metaphor" | "structural";
  setMode: (m: "metaphor" | "structural") => void;
  selectedPhraseId: string | null;
  onSelectPhrase: (phraseId: string, play: boolean) => void;
  drafts: Record<string, string> | null;
  setDrafts: (d: Record<string, string> | null) => void;
  busy: boolean;
  onOps: (ops: Record<string, unknown>[]) => Promise<void>;
}

export function phraseOfClause(version: VersionT, interpretationIds: string[]): string | null {
  const it = version.interpretations.find((i) => interpretationIds.includes(i.id));
  return it ? it.phrase_id : null;
}

export function Reading(p: Props) {
  const narr: NarrativeT | undefined =
    p.version.narratives.find((n) => n.id === p.version.active_narrative_id) ?? p.version.narratives[0];
  const status = p.analysis.interpretation_status;
  const editing = p.drafts !== null;

  const save = async () => {
    if (!narr || !p.drafts) return;
    const ops = narr.clauses
      .filter((c) => (p.drafts![c.id] ?? c.text).trim() !== c.text)
      .map((c) => ({ op: "edit_clause", narrative_id: narr.id, clause_id: c.id, text: p.drafts![c.id] }));
    if (ops.length) await p.onOps(ops);
    p.setDrafts(null);
  };

  return (
    <section className="panel reading" aria-labelledby="reading-h">
      <div className="panel-head">
        <h2 id="reading-h">Reading</h2>
        <div className="seg" role="tablist" aria-label="Reading mode">
          <button role="tab" aria-selected={p.mode === "metaphor"} className={p.mode === "metaphor" ? "on" : ""}
            onClick={() => p.setMode("metaphor")}>One way to hear it</button>
          <button role="tab" aria-selected={p.mode === "structural"} className={p.mode === "structural" ? "on" : ""}
            onClick={() => p.setMode("structural")}>Structural account</button>
        </div>
      </div>

      {p.mode === "metaphor" && !narr && (
        <div className="empty-reading" data-testid="no-reading">
          <p>No reading has been written for this passage yet. The <b>Structural account</b> tab shows what the engine
            computed. Start your own reading: each phrase gets a clause, pre-filled with the computed sentence for you to rewrite
            in your own voice. It stays linked to the same evidence.</p>
          <button className="primary" disabled={p.busy} data-testid="start-reading"
            onClick={() => p.onOps([{ op: "start_reading", title: "My reading" }])}>Start a reading</button>
        </div>
      )}

      {p.mode === "metaphor" && narr && (
        <>
          <div className="reading-meta">
            <label>
              Reading:{" "}
              <select value={narr.id} disabled={editing || p.busy} aria-label="Choose reading"
                onChange={(e) => p.onOps([{ op: "set_active_narrative", narrative_id: e.target.value }])}>
                {p.version.narratives.map((n) => (
                  <option key={n.id} value={n.id}>{n.title} ({ORIGIN_LABEL[n.origin] ?? n.origin})</option>
                ))}
              </select>
            </label>
            <span className={`badge o-${narr.origin}`}>{ORIGIN_LABEL[narr.origin] ?? narr.origin}</span>
            <span className="hint">Metaphor, not a translation: one connected reading of the evidence.</span>
          </div>

          {!editing ? (
            <p className="paragraph" data-testid="paragraph">
              {narr.clauses.map((c, i) => {
                const ph = phraseOfClause(p.version, c.interpretation_ids);
                const stale = c.interpretation_ids.some((id) => status[id]?.status === "needs_review");
                return (
                  <span key={c.id}>
                    <span
                      className={`clause ${ph === p.selectedPhraseId ? "sel" : ""} ${stale ? "stale" : ""} ${c.origin === "user_authored" ? "mine" : ""}`}
                      data-clause-id={c.id} role="button" tabIndex={0}
                      aria-label={`Clause ${i + 1}${stale ? ", needs review" : ""}: ${c.text}. Select and play its phrase.`}
                      onClick={() => ph && p.onSelectPhrase(ph, true)}
                      onKeyDown={(e) => (e.key === "Enter" || e.key === " ") && ph && p.onSelectPhrase(ph, true)}>
                      {c.text}
                      {stale && <span className="stale-mark" title="Supporting evidence changed — needs review">⚠ review</span>}
                    </span>{" "}
                  </span>
                );
              })}
            </p>
          ) : (
            <div className="edit-clauses">
              {narr.clauses.map((c, i) => (
                <label key={c.id} className="edit-row">
                  <span className="edit-idx">{i + 1}</span>
                  <textarea rows={2} value={p.drafts![c.id] ?? c.text} data-edit-clause={c.id}
                    aria-label={`Wording of clause ${i + 1}`}
                    onChange={(e) => p.setDrafts({ ...p.drafts!, [c.id]: e.target.value })} />
                </label>
              ))}
            </div>
          )}

          <div className="row">
            {!editing ? (
              <>
                <button onClick={() => p.setDrafts({})} disabled={p.busy}>Edit wording</button>
                <button onClick={() => p.onOps([{ op: "add_narrative", from_narrative_id: narr.id, title: "My reading" }])}
                  disabled={p.busy} title="Copy this reading as your own, linked to the same evidence">New reading from this</button>
              </>
            ) : (
              <>
                <button className="primary" onClick={save} disabled={p.busy}>Save wording</button>
                <button onClick={() => p.setDrafts(null)} disabled={p.busy}>Cancel</button>
              </>
            )}
            <span className="hint">Select a clause to highlight and replay its phrase.</span>
          </div>
        </>
      )}

      {p.mode === "structural" && (
        <>
          <div className="reading-meta">
            <span className="badge o-computed">computed</span>
            <span className="hint">{p.analysis.structural_account.note}</span>
          </div>
          <p className="paragraph structural" data-testid="structural">
            {p.analysis.structural_account.clauses.map((c) => (
              <span key={c.id}>
                <span className={`clause ${c.phrase_id === p.selectedPhraseId ? "sel" : ""}`} role="button" tabIndex={0}
                  data-structural-id={c.id}
                  onClick={() => p.onSelectPhrase(c.phrase_id, true)}
                  onKeyDown={(e) => (e.key === "Enter" || e.key === " ") && p.onSelectPhrase(c.phrase_id, true)}>
                  {c.text}
                </span>{" "}
              </span>
            ))}
          </p>
        </>
      )}
    </section>
  );
}
