import type { AnalysisT, PhraseT, ProjectT, VersionT } from "../types";
import { q } from "../audio/player";

interface Props {
  project: ProjectT;
  version: VersionT;
  analysis: AnalysisT;
  positionQ: number;
  playing: boolean;
  selectedPhraseId: string | null;
  highlightEventIds: Set<string>;
  changedChordIds: Set<string>;
  showDegrees: boolean;
  showSolfege: boolean;
  onSelectPhrase: (id: string) => void;
}

const W = 1000;
const LEFT = 36;
const PHRASE_H = 30;
const ROLL_TOP = PHRASE_H + 8;
const ROW = 9;
const CHORD_H = 40;

export function PianoRoll(p: Props) {
  const length = q(p.project.passage.length_q);
  const notes = p.analysis.note_table;
  const lo = Math.min(...notes.map((n) => n.midi)) - 2;
  const hi = Math.max(...notes.map((n) => n.midi)) + 2;
  const rollH = (hi - lo + 1) * ROW;
  const chordTop = ROLL_TOP + rollH + 8;
  const H = chordTop + CHORD_H + 4;
  const x = (qq: number) => LEFT + (qq / length) * (W - LEFT - 4);
  const y = (m: number) => ROLL_TOP + (hi - m) * ROW;
  const phrases = [...p.version.phrases].sort((a, b) => q(a.span.start) - q(b.span.start));
  const selected = phrases.find((ph) => ph.id === p.selectedPhraseId) ?? null;
  const inSel = (start: number) => !selected || (start >= q(selected.span.start) && start < q(selected.span.end));
  const accById = new Map(p.version.events.map((e) => [e.id, e]));

  return (
    <svg className="roll" viewBox={`0 0 ${W} ${H}`} role="img"
      aria-label="Piano roll: melody notes over time with phrase spans above and supplied chords below">
      {/* bar lines */}
      {p.project.passage.measure_map.map((m) => (
        <g key={m.label}>
          <line x1={x(q(m.span.start))} x2={x(q(m.span.start))} y1={ROLL_TOP} y2={chordTop + CHORD_H} className="barline" />
          <text x={x(q(m.span.start)) + 3} y={ROLL_TOP + 10} className="barnum">{m.label}</text>
        </g>
      ))}
      <line x1={x(length)} x2={x(length)} y1={ROLL_TOP} y2={chordTop + CHORD_H} className="barline" />
      {/* pitch guide labels for C notes */}
      {Array.from({ length: hi - lo + 1 }, (_, i) => lo + i).filter((m) => m % 12 === 0).map((m) => (
        <g key={m}>
          <line x1={LEFT} x2={W - 4} y1={y(m) + ROW / 2} y2={y(m) + ROW / 2} className="cline" />
          <text x={2} y={y(m) + ROW - 1} className="axis">C{m / 12 - 1}</text>
        </g>
      ))}
      {/* phrase lane */}
      {phrases.map((ph: PhraseT, i) => {
        const a = q(ph.span.start), b = q(ph.span.end);
        const sel = ph.id === p.selectedPhraseId;
        return (
          <g key={ph.id} className={`phrase-box ${sel ? "sel" : ""}`} data-phrase-id={ph.id}
            onClick={() => p.onSelectPhrase(ph.id)} role="button" tabIndex={0}
            aria-label={`Select phrase ${i + 1}, ${ph.label}`}
            onKeyDown={(e) => (e.key === "Enter" || e.key === " ") && p.onSelectPhrase(ph.id)}>
            <rect x={x(a) + 1} y={2} width={x(b) - x(a) - 2} height={PHRASE_H - 4} rx={5} className={`phr phr${i % 4}`} />
            <text x={x(a) + 8} y={PHRASE_H / 2 + 4} className="phrlabel">
              {`P${i + 1} · ${ph.label}${ph.boundary_origin === "user_authored" ? " · edited" : ""}`}
            </text>
          </g>
        );
      })}
      {/* melody notes */}
      {notes.map((n) => {
        const a = q(n.onset_q), d = q(n.duration_q);
        const active = p.playing && p.positionQ >= a && p.positionQ < a + d;
        const hl = p.highlightEventIds.has(n.event_id);
        const outside = n.chords.some((c) => !c.in_chord);
        const sub = [p.showDegrees && n.degree ? `^${n.degree}` : "", p.showSolfege && n.solfege ? n.solfege : ""]
          .filter(Boolean).join(" ");
        return (
          <g key={n.event_id} className={`note ${active ? "active" : ""} ${hl ? "hl" : ""} ${inSel(a) ? "" : "dim"}`}
            data-event-id={n.event_id}>
            <title>{`${n.name} · ${n.event_id} · onset ${n.onset_q} q · ${n.duration_q} q`
              + (n.degree ? ` · degree ${n.degree}` : "")
              + n.chords.map((c) => ` · ${c.position} of ${c.symbol}${c.in_chord ? "" : " (outside chord)"}`).join("")}</title>
            <rect x={x(a) + 1} y={y(n.midi)} width={Math.max(4, x(a + d) - x(a) - 2)} height={ROW}
              rx={2} className={outside ? "nr outside" : "nr"} />
            <text x={x(a) + 4} y={y(n.midi) - 2} className="nlabel">{n.name}{sub ? ` ${sub}` : ""}</text>
          </g>
        );
      })}
      {/* chord lane */}
      {p.analysis.chords.map((c) => {
        const a = q(c.span.start), b = q(c.span.end);
        const changed = p.changedChordIds.has(c.id);
        const voicing = c.realized_event_ids.map((id) => accById.get(id)?.sounding_midi).filter((m) => m != null);
        return (
          <g key={c.id} className={`chord ${changed ? "changed" : ""} ${inSel(a) ? "" : "dim"}`} data-chord-id={c.id}>
            <title>{`${c.symbol ?? "unknown chord"}${c.roman ? ` (${c.roman})` : ""} · playback voicing MIDI ${voicing.join(", ")} · ${c.origin}`}</title>
            <rect x={x(a) + 1} y={chordTop} width={x(b) - x(a) - 2} height={CHORD_H} rx={4} className="chordbox" />
            <text x={x(a) + 8} y={chordTop + 17} className="chordsym">{c.symbol ?? "?"}{changed ? "  ← changed" : ""}</text>
            <text x={x(a) + 8} y={chordTop + 32} className="roman">{c.roman ?? "key unknown"}</text>
          </g>
        );
      })}
      {/* playhead */}
      {(p.playing || p.positionQ > 0) && (
        <line x1={x(p.positionQ)} x2={x(p.positionQ)} y1={0} y2={H} className="playhead" data-testid="playhead" />
      )}
    </svg>
  );
}
