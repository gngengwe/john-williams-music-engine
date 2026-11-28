import { useState } from "react";
import { api, type PartInfo } from "../api";
import type { PayloadT } from "../types";

/** MusicXML import with explicit melody-part selection (handoff §11.4). */
export function ImportPanel({ onImported, onClose, target }: {
  onImported: (d: PayloadT) => void; onClose: () => void; target?: { id: string; title: string } | null;
}) {
  const [file, setFile] = useState<{ name: string; b64: string } | null>(null);
  const [parts, setParts] = useState<PartInfo[] | null>(null);
  const [title, setTitle] = useState("");
  const [composer, setComposer] = useState(target ? "John Williams" : "");
  const [mFrom, setMFrom] = useState("");
  const [mTo, setMTo] = useState("");
  const [redistribution, setRedistribution] = useState(target ? "not_allowed" : "unknown");
  const [part, setPart] = useState<number | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const choose = async (f: File) => {
    setErr(null); setParts(null); setPart(null);
    const buf = new Uint8Array(await f.arrayBuffer());
    let bin = "";
    for (let i = 0; i < buf.length; i += 0x8000) bin += String.fromCharCode(...buf.subarray(i, i + 0x8000));
    const b64 = btoa(bin);
    setFile({ name: f.name, b64 });
    setBusy(true);
    try {
      const info = await api.inspectImport(f.name, b64);
      setParts(info.parts);
      setTitle(target ? target.title : info.title);
    } catch (e: any) { setErr(e.message ?? String(e)); } finally { setBusy(false); }
  };

  const run = async () => {
    if (!file || part === null) return;
    setBusy(true); setErr(null);
    try {
      onImported(await api.doImport(file.name, file.b64, part, title, composer || "unknown", {
        ...(mFrom && mTo ? { measure_from: Number(mFrom), measure_to: Number(mTo) } : {}),
        catalog_id: target?.id ?? "", redistribution,
      }));
    } catch (e: any) { setErr(e.message ?? String(e)); } finally { setBusy(false); }
  };

  return (
    <section className="panel import" aria-labelledby="imp-h" data-testid="import-panel">
      <div className="panel-head"><h2 id="imp-h">Import a MusicXML passage{target ? ` for “${target.title}”` : ""}</h2><button onClick={onClose}>Close</button></div>
      {target && <p className="static-note">Williams scores are copyrighted. Use a score you obtained legitimately (for example a
        licensed edition you entered into MuseScore and exported as MusicXML). The passage stays private on this computer: it is
        stored under <code>data/</code> (git-ignored), and the hosted site and fixtures refuse non-redistributable sources.</p>}
      <p className="hint">Clean MusicXML (.musicxml, .xml or .mxl, ≤ 5 MB). Choose the melody part yourself; the engine never picks the
        highest note. Ties, rests, pickups and tuplets are kept exactly. A key without a declared mode stays unknown, and anything
        the importer can't handle is listed in the project's notes. For copyrighted scores, record where the file came from.</p>
      <input type="file" accept=".musicxml,.xml,.mxl" disabled={busy} data-testid="import-file"
        onChange={(e) => e.target.files?.[0] && choose(e.target.files[0])} />
      {parts && (
        <>
          <fieldset className="parts">
            <legend>Melody part</legend>
            {parts.map((p) => (
              <label key={p.index} className="part-row">
                <input type="radio" name="part" checked={part === p.index} onChange={() => setPart(p.index)} data-part={p.index} />
                <b>{p.name}</b> — {p.note_count} notes, {p.measures} measures, voices {p.voices.join(", ")}
                {p.has_chord_symbols ? ", chord symbols" : ", no chord symbols (harmony will be unknown)"}
              </label>
            ))}
          </fieldset>
          <div className="row">
            <label>Title <input value={title} onChange={(e) => setTitle(e.target.value)} /></label>
            <label>Composer / attribution <input value={composer} placeholder="unknown" onChange={(e) => setComposer(e.target.value)} /></label>
          </div>
          <div className="row">
            <label>Measures <input value={mFrom} onChange={(e) => setMFrom(e.target.value.replace(/[^0-9]/g, ""))} size={3}
              placeholder="first" aria-label="First measure" data-testid="m-from" /></label>
            <label>to <input value={mTo} onChange={(e) => setMTo(e.target.value.replace(/[^0-9]/g, ""))} size={3}
              placeholder="last" aria-label="Last measure" data-testid="m-to" /></label>
            <label>May this source be shared?{" "}
              <select value={redistribution} onChange={(e) => setRedistribution(e.target.value)} data-testid="redistribution">
                <option value="unknown">unknown — keep private</option>
                <option value="not_allowed">no — keep private (copyrighted)</option>
                <option value="allowed">yes — I have the right to share it</option>
              </select>
            </label>
            <button className="primary" disabled={busy || part === null} onClick={run} data-testid="import-run">Import</button>
          </div>
        </>
      )}
      {err && <p className="error">{err}</p>}
    </section>
  );
}
