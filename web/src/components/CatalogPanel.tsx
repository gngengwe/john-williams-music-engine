import { useEffect, useState } from "react";
import { api, type CatalogT, type ProfilesT } from "../api";

const ENDING_SHORT: Record<string, string> = {
  arrival_supported: "arrival", partial_arrival: "partial", open_ending: "open", continuing: "cont.", unknown: "?",
};

/** Williams validation targets (M3), public-domain comparison passages, and computed profiles. */
export function CatalogPanel(p: {
  onOpen: (projectId: string) => void;
  onImportFor: (target: { id: string; title: string }) => void;
  onClose: () => void;
  refreshKey: number;
}) {
  const [cat, setCat] = useState<CatalogT | null>(null);
  const [prof, setProf] = useState<ProfilesT | null>(null);
  const [busy, setBusy] = useState<string | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const reload = () => {
    api.catalog().then(setCat).catch((e) => setErr(String(e.message ?? e)));
    api.profiles().then(setProf).catch(() => {});
  };
  useEffect(reload, [p.refreshKey]);

  const build = async (id: string) => {
    setBusy(id); setErr(null);
    try { await api.buildTarget(id); reload(); } catch (e: any) { setErr(e.message ?? String(e)); } finally { setBusy(null); }
  };
  if (!cat) return <section className="panel catalog"><p>Loading catalog…</p>{err && <p className="error">{err}</p>}</section>;
  const m = (row: ProfilesT["rows"][0], k: string) => row.metrics[k];

  return (
    <section className="panel catalog" aria-labelledby="cat-h" data-testid="catalog">
      <div className="panel-head"><h2 id="cat-h">John Williams targets &amp; comparison set</h2><button onClick={p.onClose}>Close</button></div>
      <p className="hint">{cat.note}</p>

      <h3>Williams validation targets <span className="sub">titles and questions only — no notes are included</span></h3>
      <table className="cat">
        <thead><tr><th>#</th><th>Target</th><th>Question to test</th><th>Status</th><th></th></tr></thead>
        <tbody>
          {[...cat.williams].sort((a, b) => (a.priority ?? 0) - (b.priority ?? 0)).map((t) => (
            <tr key={t.id} data-target={t.id}>
              <td>{t.priority}</td>
              <td><b>{t.title}</b><br /><span className="hint">{t.work} ({t.year})</span></td>
              <td>{t.purpose}<details><summary className="hint">what to supply</summary>{t.supply}</details></td>
              <td>{t.projects.length
                ? t.projects.map((x) => <button key={x.project_id} className="link" onClick={() => p.onOpen(x.project_id)}>🔒 {x.title}</button>)
                : <span className="badge warn">source needed</span>}</td>
              <td><button onClick={() => p.onImportFor({ id: t.id, title: t.title })} data-import-for={t.id}>Import score…</button></td>
            </tr>
          ))}
        </tbody>
      </table>

      <h3>Comparison passages <span className="sub">public-domain compositions from music21's bundled corpus; kept local</span></h3>
      <table className="cat">
        <thead><tr><th>Passage</th><th>Controls for</th><th>Status</th></tr></thead>
        <tbody>
          {cat.comparison.map((t) => (
            <tr key={t.id} data-target={t.id}>
              <td><b>{t.title}</b><br /><span className="hint">{t.composer}</span></td>
              <td>{t.controls_for}</td>
              <td>{t.projects.length
                ? <button className="link" onClick={() => p.onOpen(t.projects[0].project_id)}>Open</button>
                : <button disabled={busy !== null} onClick={() => build(t.id)} data-build={t.id}>{busy === t.id ? "Building…" : "Build"}</button>}</td>
            </tr>
          ))}
        </tbody>
      </table>
      {cat.comparison.some((t) => !t.projects.length) && (
        <button disabled={busy !== null} data-testid="build-all" onClick={async () => {
          for (const t of cat.comparison.filter((x) => !x.projects.length)) await build(t.id);
        }}>Build all comparison passages</button>
      )}

      {prof && (
        <>
          <h3>Passage profiles <span className="sub">{prof.caveat}</span></h3>
          <div className="table-scroll">
            <table className="cat profiles" data-testid="profiles">
              <thead><tr>
                <th>Passage</th>
                {["notes", "range_semitones", "step_share", "leap_share", "largest_leap", "bars_reusing_material", "phrase_endings"].map((k) => (
                  <th key={k} title={prof.definitions[k]}>{k.replace(/_/g, " ")}</th>
                ))}
              </tr></thead>
              <tbody>
                {prof.rows.map((r) => (
                  <tr key={r.project_id} className={r.catalog_id.startsWith("jw-") ? "jw" : ""}>
                    <td><button className="link" onClick={() => p.onOpen(r.project_id)}>{r.publishable ? "" : "🔒 "}{r.title}</button>
                      <br /><span className="hint">{r.attribution}</span></td>
                    <td>{m(r, "notes")}</td>
                    <td>{m(r, "range_semitones")}</td>
                    <td>{Math.round(m(r, "step_share") * 100)}%</td>
                    <td>{Math.round(m(r, "leap_share") * 100)}%</td>
                    <td>{m(r, "largest_leap")}</td>
                    <td>{Math.round(m(r, "bars_reusing_material") * 100)}%</td>
                    <td>{(m(r, "phrase_endings") as string[]).map((e) => ENDING_SHORT[e] ?? e).join(" · ")}
                      {!m(r, "context").key && <span className="hint"> (key unknown)</span>}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <p className="hint">Hover a column heading for its definition. 🔒 = private source: stays on this computer and is never committed or published.</p>
        </>
      )}
      {err && <p className="error">{err}</p>}
    </section>
  );
}
