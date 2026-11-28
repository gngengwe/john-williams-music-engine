import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { api, ApiError, DEFAULT_PROJECT } from "./api";
import type { PayloadT } from "./types";
import { Player, q, renderOffline } from "./audio/player";
import { PianoRoll } from "./components/PianoRoll";
import { Reading } from "./components/Reading";
import { Evidence } from "./components/Evidence";
import { Compare } from "./components/Compare";
import { ContextPanel } from "./components/ContextPanel";
import { ORIGIN_LABEL, positionLabel } from "./labels";
import { HeroContour, LogoMark } from "./components/Brand";
import { staticSnapshotOutdated } from "./staticApi";
import { ImportPanel } from "./components/ImportPanel";
import { CatalogPanel } from "./components/CatalogPanel";

const player = new Player();

export default function App() {
  const initialPid = () => (!api.isStatic && location.hash.length > 1 ? decodeURIComponent(location.hash.slice(1)) : DEFAULT_PROJECT);
  const [projectId, setProjectId] = useState<string>(initialPid);
  const [projects, setProjects] = useState<{ project_id: string; title: string; publishable?: boolean }[]>([]);
  const [showImport, setShowImport] = useState(false);
  const [importTarget, setImportTarget] = useState<{ id: string; title: string } | null>(null);
  const [showCatalog, setShowCatalog] = useState(false);
  const [data, setData] = useState<PayloadT | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [savedNote, setSavedNote] = useState<string>("");
  const [listenId, setListenId] = useState<string>("A");
  const [phraseId, setPhraseId] = useState<string | null>("phrase-1");
  const [mode, setMode] = useState<"metaphor" | "structural">("metaphor");
  const [drafts, setDrafts] = useState<Record<string, string> | null>(null);
  const [showDegrees, setShowDegrees] = useState(true);
  const [showSolfege, setShowSolfege] = useState(false);
  const [loop, setLoop] = useState(false);
  const [highlightObs, setHighlightObs] = useState<string | null>(null);
  const [, force] = useState(0);
  const [pos, setPos] = useState(0);
  const [outdated, setOutdated] = useState(false);
  useEffect(() => { if (api.isStatic) staticSnapshotOutdated().then(setOutdated); }, [data?.project.revision]);
  const raf = useRef<number>(0);
  const loadedPid = useRef<string | null>(null);

  const load = useCallback(async () => {
    try {
      const d = await api.load(projectId);
      if (loadedPid.current !== d.project.project_id) {
        // switching passage: reset playback and view state (outside any state updater)
        loadedPid.current = d.project.project_id;
        player.reset();
        setListenId("A");
        setPhraseId(d.project.versions[0].phrases[0]?.id ?? null);
        setMode(d.project.versions[0].narratives.length ? "metaphor" : "structural");
        setDrafts(null);
      }
      setData(d);
      setListenId((cur) => (d.project.versions.some((v) => v.id === cur) ? cur : d.project.active_version_id));
      setError(null);
    } catch (e) {
      setError(String(e));
    }
  }, [projectId]);
  useEffect(() => { load(); }, [load]);
  useEffect(() => { api.list().then(setProjects).catch(() => {}); }, [data?.project.project_id, data?.project.revision]);
  useEffect(() => { if (!api.isStatic) history.replaceState(null, "", "#" + encodeURIComponent(projectId)); }, [projectId]);

  useEffect(() => {
    player.onChange = () => force((n) => n + 1);
    const tick = () => {
      setPos(player.positionQ());
      raf.current = requestAnimationFrame(tick);
    };
    raf.current = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf.current);
  }, []);

  const project = data?.project;
  const version = project?.versions.find((v) => v.id === listenId) ?? project?.versions[0];
  const analysis = version && data ? data.analyses[version.id] : undefined;
  // Compare A with the version being listened to, or with the latest variant.
  const bId = listenId !== "A" && project?.versions.some((v) => v.id === listenId)
    ? listenId : project?.versions[project.versions.length - 1]?.id;
  const comparison = bId && bId !== "A" && data ? data.comparisons[bId] ?? null : null;
  const qpm = project?.passage.tempo_qpm ?? 96;
  const length = project ? q(project.passage.length_q) : 32;

  const commit = useCallback(async (fn: () => Promise<PayloadT>, note: string) => {
    setBusy(true);
    try {
      const d = await fn();
      setData(d);
      setSavedNote(`${note} — saved as revision ${d.project.revision}`);
      setError(null);
      return d;
    } catch (e) {
      if (e instanceof ApiError && e.status === 409) {
        setError("This project changed elsewhere; reloaded the latest revision. Please redo the edit.");
        await load();
      } else setError(e instanceof ApiError ? `${e.field}: ${e.message}` : String(e));
      return null;
    } finally {
      setBusy(false);
    }
  }, [load]);

  const onOps = useCallback(async (ops: Record<string, unknown>[]) => {
    if (!project || !version) return;
    await commit(() => api.edits(project.project_id, project.revision, version.id, ops), "Edit");
  }, [commit, project, version]);

  // ---- playback -----------------------------------------------------------
  const playSpan = useCallback(async (start: number, end: number, versionId?: string, fromQ?: number) => {
    const v = project?.versions.find((x) => x.id === (versionId ?? listenId));
    if (!v) return;
    await player.play({ events: v.events, qpm, spanStart: start, spanEnd: end, fromQ, loop, label: v.id });
  }, [project, listenId, qpm, loop]);

  const selectedPhrase = version?.phrases.find((p) => p.id === phraseId) ?? null;
  const spanForPlay = (): [number, number] =>
    loop && selectedPhrase ? [q(selectedPhrase.span.start), q(selectedPhrase.span.end)] : [0, length];

  const onPlayPause = async () => {
    if (player.status === "playing") return player.pause();
    if (player.status === "paused" && player.request) {
      const v = project!.versions.find((x) => x.id === listenId)!;
      return player.resume(v.events);
    }
    const [s, e] = spanForPlay();
    await playSpan(s, e);
  };

  const onSelectPhrase = async (id: string, play: boolean) => {
    if (player.status === "paused" && id !== phraseId) player.stop();  // a paused request must not resume the old phrase
    setPhraseId(id);
    const ph = version?.phrases.find((p) => p.id === id);
    if (play && ph) await playSpan(q(ph.span.start), q(ph.span.end));
  };

  const switchVersion = async (id: string) => {
    setListenId(id);
    if (player.status === "playing" && player.request && project) {
      // A/B switch at the same score position: reschedule from here with the other events.
      const v = project.versions.find((x) => x.id === id)!;
      const here = player.positionQ();
      await player.play({ ...player.request, events: v.events, fromQ: here, label: id });
    }
  };

  const changedChordIds = useMemo(() => new Set(
    version && version.variation ? version.variation.changed_context_ids as string[] : []), [version]);
  const highlightEvents = useMemo(() => {
    const o = analysis?.observations.find((x) => x.id === highlightObs);
    return new Set(o ? o.evidence_event_ids : []);
  }, [analysis, highlightObs]);

  // Debug/verification hook (read-only views of the real player state).
  useEffect(() => {
    (window as any).__jwme = {
      player, q, renderOffline, getData: () => data, listenId,
      positionQ: () => player.positionQ(), status: () => player.status,
      activeVoices: () => player.activeVoices(), log: () => player.log, schedule: () => player.lastSchedule,
      request: () => player.request,
    };
  }, [data, listenId]);

  if (error && !data) return <div className="app"><p className="error">Could not load the project: {error}. Is the engine running (python -m engine serve)?</p></div>;
  if (!data || !project || !version || !analysis) return <div className="app"><p>Loading…</p></div>;

  const source = project.sources[0];
  const statusLabel = player.status === "playing" ? `Playing ${player.request?.label ?? ""}` : player.status === "paused" ? "Paused" : "Stopped";
  const narrOrigins = version.narratives.find((n) => n.id === version.active_narrative_id)?.origin;

  return (
    <div className="app">
      <header className="hero">
        <div className="hero-art" aria-hidden="true" />
        <div className="hero-inner">
          <div className="brand">
            <LogoMark size={46} />
            <div>
              <p className="eyebrow">Musical-language workbench · M2</p>
              <h1>John Williams Music Engine</h1>
              <p className="source-chip" data-testid="source-chip">
                {source.kind === "synthetic_fixture"
                  ? "Now playing: a synthetic demo melody — not John Williams music"
                  : `Now playing: ${project.title} — ${String(source.composer_attribution).split(";")[0]}`}
              </p>
            </div>
            <div className="save-state" aria-live="polite">
              <span className="badge rev">revision {project.revision}</span>
              {savedNote && <span className="saved" data-testid="saved-note">{savedNote}</span>}
              <button className="ghost" onClick={load} title="Reload the saved project">Reload</button>
              {!api.isStatic && <a className="btn ghost" href={api.exportUrl(project.project_id)} download>Export JSON</a>}
              {!api.isStatic && <a className="btn ghost" href={api.exportXmlUrl(project.project_id, version.id)} download
                title="Melody, measures, key/meter/tempo and chord symbols; see docs for what is not preserved">Export MusicXML</a>}
            </div>
          </div>
          {!api.isStatic && (
            <div className="row picker">
              <label className="ghost-label">Passage{" "}
                <select value={projectId} onChange={(e) => setProjectId(e.target.value)} data-testid="project-picker" aria-label="Passage">
                  {(projects.length ? projects : [{ project_id: projectId, title: project.title }]).map((x) => (
                    <option key={x.project_id} value={x.project_id}>{"publishable" in x && x.publishable === false ? "🔒 " : ""}{x.title}</option>))}
                </select>
              </label>
              <button className="ghost" onClick={() => { setImportTarget(null); setShowImport((x) => !x); }} data-testid="open-import">Import MusicXML…</button>
              <button className="ghost" onClick={() => setShowCatalog((x) => !x)} data-testid="open-catalog">Williams targets &amp; comparisons</button>
            </div>
          )}
          <p className="tagline">Hear a passage as a connected sequence of musical actions, inspect the evidence behind each reading, change one musical decision, and hear what changes.</p>
          <p className="source" data-testid="source-line">
            <b>{project.title}</b> — {project.subtitle}. Source: {source.provenance}; {source.composer_attribution}.
          </p>
        </div>
        <HeroContour notes={analysis.note_table} lengthQ={length} positionQ={pos} />
      </header>
      {api.isStatic && (
        <p className="static-note" data-testid="static-note">Hosted demo: every musical fact on this page was computed ahead of time by the
          Python engine. Your wording edits, readings and review marks are saved in this browser only. Re-segmenting phrases and
          correcting the key need the local engine (see the README on GitHub).</p>
      )}
      {api.isStatic && outdated && (
        <p className="static-note" data-testid="outdated-note">The demo has been updated since you saved edits in this browser.
          You are seeing your saved copy. Use “Reset demo” under Details to load the new version (this clears your browser edits).</p>
      )}
      {error && <p className="error" role="alert">{error}</p>}
      {showCatalog && <CatalogPanel refreshKey={projects.length} onClose={() => setShowCatalog(false)}
        onOpen={(id) => { setShowCatalog(false); setProjectId(id); }}
        onImportFor={(t) => { setImportTarget(t); setShowImport(true); setShowCatalog(false); }} />}
      {showImport && <ImportPanel key={importTarget?.id ?? "plain"} target={importTarget} onClose={() => setShowImport(false)}
        onImported={(d) => { setShowImport(false); setData(null); setProjectId(d.project.project_id); }} />}
      {project.sources.some((s) => s.usage?.redistribution !== "allowed") && (
        <p className="private-note" data-testid="private-note">🔒 Private source ({project.sources.map((s) => s.usage?.redistribution ?? "unknown").join(", ")}):
          this passage stays on this computer. It is never committed to GitHub or published to the hosted site.</p>
      )}
      {project.notes.length > 0 && project.versions[0].events.some((e) => e.origin === "source_notated") && (
        <details className="panel import-notes">
          <summary>Import notes for this passage ({project.notes.length})</summary>
          <ul>{project.notes.map((n, i) => <li key={i}>{n}</li>)}</ul>
        </details>
      )}

      <section className="panel transport" aria-label="Playback">
        <div className="row">
          <button className="primary big" onClick={onPlayPause} data-testid="play" aria-label={player.status === "playing" ? "Pause" : "Play"}>
            {player.status === "playing" ? "❚❚ Pause" : player.status === "paused" ? "▶ Resume" : "▶ Play"}
          </button>
          <button onClick={() => player.stop()} data-testid="stop">■ Stop</button>
          <label className="tog"><input type="checkbox" checked={loop} onChange={(e) => { setLoop(e.target.checked); if (player.status === "paused") player.stop(); }} data-testid="loop" /> Loop selected phrase</label>
          <label className="tog"><input type="checkbox" checked={!player.muted.melody} onChange={(e) => player.setMuted("melody", !e.target.checked)} data-testid="melody-on" /> Melody</label>
          <label className="tog"><input type="checkbox" checked={!player.muted.accompaniment} onChange={(e) => player.setMuted("accompaniment", !e.target.checked)} data-testid="acc-on" /> Accompaniment</label>
          <span className="divider" />
          <label className="tog"><input type="checkbox" checked={showDegrees} onChange={(e) => setShowDegrees(e.target.checked)} /> Scale degrees</label>
          <label className="tog"><input type="checkbox" checked={showSolfege} onChange={(e) => setShowSolfege(e.target.checked)} /> Solfège (movable do, major only)</label>
        </div>
        <div className="row small">
          <span data-testid="transport-status">{statusLabel}</span>
          <span data-testid="position">{positionLabel(Math.min(pos, length - 1e-6), project.passage.measure_map)} · {(pos * 60 / qpm).toFixed(1)} s of {(length * 60 / qpm).toFixed(0)} s</span>
          <span>Listening to <b>{version.label}</b> · {qpm} BPM · synthesized rendering of the supplied events, not a recording</span>
        </div>
        <PianoRoll project={project} version={version} analysis={analysis} positionQ={pos}
          playing={player.status !== "stopped"} selectedPhraseId={phraseId} highlightEventIds={highlightEvents}
          changedChordIds={changedChordIds} showDegrees={showDegrees} showSolfege={showSolfege}
          onSelectPhrase={(id) => onSelectPhrase(id, false)} />
        <p className="legend">Notes with a dashed outline lie outside the supplied chord. Phrase boxes are clickable. Hover a note or chord for details.</p>
      </section>

      <div className="cols">
        <div className="col">
          <Reading version={version} analysis={analysis} mode={mode} setMode={setMode} selectedPhraseId={phraseId}
            onSelectPhrase={onSelectPhrase} drafts={drafts} setDrafts={setDrafts} busy={busy} onOps={onOps} />
          <Compare project={project} baseAnalysis={data.analyses[project.versions[0].id]} comparison={comparison}
            listenVersionId={listenId} setListenVersion={switchVersion} busy={busy}
            fixedOffer={api.isStatic ? { chordId: "chord-bar8", symbol: "G7" } : undefined}
            onCreate={async (span, symbol) => {
              const d = await commit(() => api.replaceHarmony(project.project_id, project.revision, "A", span, symbol), "New version created");
              if (d) {
                const nv = d.project.versions[d.project.versions.length - 1];
                setListenId(nv.id);
                const ph = nv.phrases.find((x) => q(x.span.start) <= q(span.start) && q(span.start) < q(x.span.end));
                if (ph) setPhraseId(ph.id);
              }
            }}
            onPlayEnding={(vid) => {
              const v = project.versions.find((x) => x.id === vid)!;
              const lastPh = [...v.phrases].sort((a, b) => q(a.span.start) - q(b.span.start)).pop()!;
              setListenId(vid); setPhraseId(lastPh.id); playSpan(q(lastPh.span.start), q(lastPh.span.end), vid);
            }} />
          <ContextPanel version={version} analysis={analysis} busy={busy} onOps={onOps} localOnly={api.isStatic}
            measureMap={project.passage.measure_map} />
        </div>
        <div className="col">
          {phraseId && <Evidence version={version} analysis={analysis} comparison={comparison} phraseId={phraseId}
            showDegrees={showDegrees} showSolfege={showSolfege} highlightObsId={highlightObs} setHighlightObs={setHighlightObs}
            busy={busy} onOps={onOps}
            onUseSuggestion={(cid, text) => { setMode("metaphor"); setDrafts({ [cid]: text }); }}
            measureMap={project.passage.measure_map} />}
        </div>
      </div>

      <details className="panel details">
        <summary>Details: provenance, validation, revisions</summary>
        <h3>Source</h3>
        <pre>{JSON.stringify(source, null, 2)}</pre>
        <h3>Origins in view</h3>
        <p>Reading: {ORIGIN_LABEL[narrOrigins ?? ""] ?? narrOrigins}. Interpretations: {version.interpretations.map((i) => `${i.id} (${ORIGIN_LABEL[i.origin] ?? i.origin})`).join(", ")}.
          Observations: {analysis.observations.filter((o) => o.origin === "computed").length} computed, {analysis.observations.filter((o) => o.origin === "heuristic_proposal").length} rule-based candidates.</p>
        <h3>Reference validation ({version.id})</h3>
        <p data-testid="validation">{analysis.validation.ok ? "✓ all references resolve" : `✗ ${analysis.validation.errors.length} errors`}
          {analysis.validation.warnings.length > 0 && ` · ${analysis.validation.warnings.length} warnings`}</p>
        {version.variation && <><h3>Variation request</h3><pre>{JSON.stringify(version.variation.request, null, 2)}</pre></>}
        <h3>Revision history</h3>
        <ol className="history" reversed>
          {[...data.history].reverse().map((h) => (
            <li key={h.revision}>r{h.revision} · {h.at} · {h.kind}: {h.summary}
              {h.revision !== project.revision && !api.isStatic && (
                <button className="link" disabled={busy}
                  onClick={() => commit(() => api.revert(project.project_id, project.revision, h.revision), `Restored revision ${h.revision}`)}>restore</button>
              )}
            </li>
          ))}
        </ol>
        <button disabled={busy} onClick={() => {
          if (confirm("Reset the demo to the bundled fixture? Earlier revisions stay in the history.")) {
            commit(() => api.reset(project.project_id, project.revision), "Reset to the bundled version");
            setListenId("A");
          }
        }}>Reset demo to fixture</button>
        <p className="hint">Engine {data.engine_version} · schema {project.schema_version} · no model API, no network service.</p>
      </details>
    </div>
  );
}
