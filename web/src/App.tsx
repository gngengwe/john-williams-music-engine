import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { api, ApiError } from "./api";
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

const player = new Player();

export default function App() {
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

  const load = useCallback(async () => {
    try {
      const d = await api.load();
      setData(d);
      setListenId((cur) => (d.project.versions.some((v) => v.id === cur) ? cur : d.project.active_version_id));
      setError(null);
    } catch (e) {
      setError(String(e));
    }
  }, []);
  useEffect(() => { load(); }, [load]);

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
  const bId = project?.versions.find((v) => v.id !== "A")?.id;
  const comparison = bId && data ? data.comparisons[bId] : null;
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
    await commit(() => api.edits(project.revision, version.id, ops), "Edit");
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
              <p className="eyebrow">Musical-language workbench · M1</p>
              <h1>John Williams Music Engine</h1>
            </div>
            <div className="save-state" aria-live="polite">
              <span className="badge rev">revision {project.revision}</span>
              {savedNote && <span className="saved" data-testid="saved-note">{savedNote}</span>}
              <button className="ghost" onClick={load} title="Reload the saved project">Reload</button>
              {!api.isStatic && <a className="btn ghost" href={api.exportUrl()} download>Export JSON</a>}
            </div>
          </div>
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

      <section className="panel transport" aria-label="Playback">
        <div className="row">
          <button className="primary big" onClick={onPlayPause} data-testid="play" aria-label={player.status === "playing" ? "Pause" : "Play"}>
            {player.status === "playing" ? "❚❚ Pause" : player.status === "paused" ? "▶ Resume" : "▶ Play"}
          </button>
          <button onClick={() => player.stop()} data-testid="stop">■ Stop</button>
          <label className="tog"><input type="checkbox" checked={loop} onChange={(e) => setLoop(e.target.checked)} data-testid="loop" /> Loop selected phrase</label>
          <label className="tog"><input type="checkbox" checked={!player.muted.melody} onChange={(e) => player.setMuted("melody", !e.target.checked)} data-testid="melody-on" /> Melody</label>
          <label className="tog"><input type="checkbox" checked={!player.muted.accompaniment} onChange={(e) => player.setMuted("accompaniment", !e.target.checked)} data-testid="acc-on" /> Accompaniment</label>
          <span className="divider" />
          <label className="tog"><input type="checkbox" checked={showDegrees} onChange={(e) => setShowDegrees(e.target.checked)} /> Scale degrees</label>
          <label className="tog"><input type="checkbox" checked={showSolfege} onChange={(e) => setShowSolfege(e.target.checked)} /> Solfège (movable do, major only)</label>
        </div>
        <div className="row small">
          <span data-testid="transport-status">{statusLabel}</span>
          <span data-testid="position">{positionLabel(Math.min(pos, length - 1e-6))} · {(pos * 60 / qpm).toFixed(1)} s of {(length * 60 / qpm).toFixed(0)} s</span>
          <span>Listening to <b>{version.label}</b> · {qpm} BPM · synthesized rendering of the supplied events, not a recording</span>
        </div>
        <PianoRoll project={project} version={version} analysis={analysis} positionQ={pos}
          playing={player.status !== "stopped"} selectedPhraseId={phraseId} highlightEventIds={highlightEvents}
          changedChordIds={changedChordIds} showDegrees={showDegrees} showSolfege={showSolfege}
          onSelectPhrase={(id) => onSelectPhrase(id, false)} />
        <p className="legend">Notes with a dashed outline lie outside the supplied chord. Phrases P1–P4 are clickable. Hover a note or chord for details.</p>
      </section>

      <div className="cols">
        <div className="col">
          <Reading version={version} analysis={analysis} mode={mode} setMode={setMode} selectedPhraseId={phraseId}
            onSelectPhrase={onSelectPhrase} drafts={drafts} setDrafts={setDrafts} busy={busy} onOps={onOps} />
          <Compare project={project} comparison={comparison} listenVersionId={listenId} setListenVersion={switchVersion}
            busy={busy}
            onCreateB={async () => {
              const d = await commit(() => api.replaceHarmony(project.revision, "A", { start: "28", end: "32" }, "G7"), "Version B created");
              if (d) { setListenId(d.project.versions[d.project.versions.length - 1].id); setPhraseId("phrase-4"); }
            }}
            onPlayEnding={(vid) => { setListenId(vid); setPhraseId("phrase-4"); playSpan(24, 32, vid); }} />
          <ContextPanel version={version} analysis={analysis} busy={busy} onOps={onOps} localOnly={api.isStatic} />
        </div>
        <div className="col">
          {phraseId && <Evidence version={version} analysis={analysis} comparison={comparison} phraseId={phraseId}
            showDegrees={showDegrees} showSolfege={showSolfege} highlightObsId={highlightObs} setHighlightObs={setHighlightObs}
            busy={busy} onOps={onOps}
            onUseSuggestion={(cid, text) => { setMode("metaphor"); setDrafts({ [cid]: text }); }} />}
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
                  onClick={() => commit(() => api.revert(project.revision, h.revision), `Restored revision ${h.revision}`)}>restore</button>
              )}
            </li>
          ))}
        </ol>
        <button disabled={busy} onClick={() => {
          if (confirm("Reset the demo to the bundled fixture? Earlier revisions stay in the history.")) {
            commit(() => api.reset(project.revision), "Reset to fixture");
            setListenId("A");
          }
        }}>Reset demo to fixture</button>
        <p className="hint">Engine {data.engine_version} · schema {project.schema_version} · no model API, no network service.</p>
      </details>
    </div>
  );
}
