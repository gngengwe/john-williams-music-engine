// Playback adapter: canonical events (rational quarter-note strings) -> Tone.js.
//
// This is the only place quarter notes become floating-point seconds. Every
// play() call clears the transport and schedules a fresh, clipped event list,
// so seeking, pausing, looping and A/B switching cannot double-schedule.
import * as Tone from "tone";
import type { EventT } from "../types";

export const q = (s: string): number => {
  const [n, d] = s.split("/");
  return d ? Number(n) / Number(d) : Number(n);
};

export type PartName = "melody" | "accompaniment";

export interface ClippedNote {
  id: string;
  part: PartName;
  midi: number;
  velocity: number;
  startQ: number; // absolute score time (q) where sound begins in this pass
  endQ: number;
}

/** Notes overlapping [spanStart, spanEnd), clipped to the span (handoff §12.1). */
export function clipToSpan(events: EventT[], spanStart: number, spanEnd: number): ClippedNote[] {
  const out: ClippedNote[] = [];
  for (const e of events) {
    if (e.kind !== "note" || e.sounding_midi == null) continue;
    const on = q(e.onset_q);
    const off = on + q(e.duration_q);
    if (on >= spanEnd || off <= spanStart) continue;
    out.push({
      id: e.id,
      part: e.part_id === "melody" ? "melody" : "accompaniment",
      midi: e.sounding_midi,
      velocity: e.velocity,
      startQ: Math.max(on, spanStart),
      endQ: Math.min(off, spanEnd),
    });
  }
  return out.sort((a, b) => a.startQ - b.startQ || a.midi - b.midi);
}

export interface TriggerLog {
  id: string;
  part: PartName;
  midi: number;
  transportTime: number;
  durationS: number;
  pass: number;
  gen: number; // play() call that scheduled it
}

export function makeSynths(destination?: Tone.InputNode) {
  const melodyBus = new Tone.Volume(-4);
  const accBus = new Tone.Volume(-7);
  const melody = new Tone.PolySynth(Tone.Synth, {
    oscillator: { type: "triangle" },
    envelope: { attack: 0.01, decay: 0.12, sustain: 0.55, release: 0.35 },
  }).connect(melodyBus);
  const acc = new Tone.PolySynth(Tone.Synth, {
    // Triangle (odd overtones) so low chords stay audible on small speakers.
    oscillator: { type: "triangle" },
    envelope: { attack: 0.02, decay: 0.3, sustain: 0.7, release: 0.5 },
  }).connect(accBus);
  melody.maxPolyphony = 16;
  acc.maxPolyphony = 16;
  if (destination) {
    melodyBus.connect(destination);
    accBus.connect(destination);
  } else {
    melodyBus.toDestination();
    accBus.toDestination();
  }
  return { melody, acc, melodyBus, accBus };
}

type Status = "stopped" | "playing" | "paused";

export interface PlayRequest {
  events: EventT[];
  qpm: number;
  spanStart: number;
  spanEnd: number;
  fromQ?: number;
  loop?: boolean;
  label?: string;
}

export class Player {
  status: Status = "stopped";
  private synths: ReturnType<typeof makeSynths> | null = null;
  private req: PlayRequest | null = null;
  private pausedAtQ = 0;
  private generation = 0;
  private pass = 0;
  log: TriggerLog[] = [];
  lastSchedule: ClippedNote[] = [];
  muted: Record<PartName, boolean> = { melody: false, accompaniment: false };
  onChange: () => void = () => {};

  private get transport() {
    return Tone.getTransport();
  }

  async ensureAudio() {
    await Tone.start(); // must follow a user gesture (Tone.js autoplay guidance)
    if (!this.synths) {
      this.synths = makeSynths();
      this.applyMute();
    }
  }

  get request() {
    return this.req;
  }

  setMuted(part: PartName, muted: boolean) {
    this.muted[part] = muted;
    this.applyMute();
    this.onChange();
  }

  private applyMute() {
    if (!this.synths) return;
    this.synths.melodyBus.mute = this.muted.melody;
    this.synths.accBus.mute = this.muted.accompaniment;
  }

  /** Clear everything scheduled and silence sounding voices. */
  private clear() {
    this.generation += 1;
    const t = this.transport;
    t.stop();
    t.cancel(0);
    t.loop = false;
    t.position = 0;
    this.synths?.melody.releaseAll();
    this.synths?.acc.releaseAll();
  }

  async play(r: PlayRequest) {
    await this.ensureAudio();
    this.clear();
    const gen = this.generation;
    const synths = this.synths!;
    const spq = 60 / r.qpm;
    const from = Math.min(Math.max(r.fromQ ?? r.spanStart, r.spanStart), r.spanEnd - 1e-9);
    const offsetS = (from - r.spanStart) * spq;
    const lengthS = (r.spanEnd - r.spanStart) * spq;
    const notes = clipToSpan(r.events, r.spanStart, r.spanEnd);
    this.req = { ...r, fromQ: from };
    this.lastSchedule = notes;
    this.pass = 0;
    const t = this.transport;

    const trigger = (n: ClippedNote, time: number, durS: number, transportTime: number) => {
      if (gen !== this.generation) return;
      const synth = n.part === "melody" ? synths.melody : synths.acc;
      synth.triggerAttackRelease(Tone.Frequency(n.midi, "midi").toFrequency(), durS, time, n.velocity);
      this.log.push({ id: n.id, part: n.part, midi: n.midi, transportTime, durationS: durS, pass: this.pass, gen });
    };

    // Audio-clock time at which the transport will reach offsetS.
    const startAt = Tone.now() + 0.05;
    const direct: [ClippedNote, number][] = [];
    for (const n of notes) {
      const startS = (n.startQ - r.spanStart) * spq;
      const durS = (n.endQ - n.startQ) * spq;
      const atOffset = Math.abs(startS - offsetS) < 1e-9 && offsetS > 0;
      if (atOffset && !r.loop) {
        // Tone can skip a timeline event placed exactly at a non-zero start
        // offset, so onsets there are triggered directly on the audio clock.
        direct.push([n, durS]);
      } else if (startS + 1e-9 >= offsetS || r.loop) {
        // Timeline events repeat on every loop pass; onsets before the start
        // offset are first heard on the next pass.
        t.schedule((time) => trigger(n, time, durS, startS), startS);
      }
      if (startS < offsetS - 1e-9 && startS + durS > offsetS + 1e-9) {
        // A note already sounding at the start offset: render its remainder once.
        direct.push([n, startS + durS - offsetS]);
      }
    }
    if (r.loop) {
      t.loop = true;
      t.loopStart = 0;
      t.loopEnd = lengthS;
      t.schedule(() => {
        if (gen === this.generation) this.pass += 1;
      }, Math.max(0, lengthS - 1e-4));
    } else {
      t.scheduleOnce((time) => {
        Tone.getDraw().schedule(() => {
          if (gen !== this.generation) return;
          this.clear();
          this.status = "stopped";
          this.pausedAtQ = r.spanStart;
          this.onChange();
        }, time);
      }, lengthS);
    }
    t.start(startAt, offsetS);
    for (const [n, durS] of direct) trigger(n, startAt, durS, offsetS);
    this.status = "playing";
    this.onChange();
  }

  /** Current score position in quarter notes, from the transport clock. */
  positionQ(): number {
    if (!this.req) return 0;
    if (this.status === "paused" || this.status === "stopped") return this.pausedAtQ;
    const spq = 60 / this.req.qpm;
    const seconds = Math.max(0, this.transport.seconds);
    return Math.min(this.req.spanStart + seconds / spq, this.req.spanEnd);
  }

  pause() {
    if (this.status !== "playing") return;
    this.pausedAtQ = this.positionQ();
    this.clear();
    this.status = "paused";
    this.onChange();
  }

  async resume(events?: EventT[]) {
    if (!this.req) return;
    await this.play({ ...this.req, events: events ?? this.req.events, fromQ: this.pausedAtQ });
  }

  stop() {
    this.clear();
    this.status = "stopped";
    this.pausedAtQ = this.req ? this.req.spanStart : 0;
    this.onChange();
  }

  /** Forget the current request entirely (used when switching passage). */
  reset() {
    this.clear();
    this.status = "stopped";
    this.req = null;
    this.pausedAtQ = 0;
    this.onChange();
  }

  activeVoices(): number {
    if (!this.synths) return 0;
    return this.synths.melody.activeVoices + this.synths.acc.activeVoices;
  }
}

/**
 * Render a version offline (no speakers needed) with the same synth settings.
 * Used by the browser verification script to check the A/B audio difference
 * on actual rendered samples rather than on labels.
 */
export async function renderOffline(events: EventT[], qpm: number, parts: Record<PartName, boolean>,
  spanStart: number, spanEnd: number, tailS = 0.6, sampleRate = 22050): Promise<Float32Array> {
  const spq = 60 / qpm;
  const notes = clipToSpan(events, spanStart, spanEnd).filter((n) => parts[n.part]);
  const buffer = await Tone.Offline(({ destination }) => {
    const s = makeSynths(destination);
    for (const n of notes) {
      const synth = n.part === "melody" ? s.melody : s.acc;
      synth.triggerAttackRelease(Tone.Frequency(n.midi, "midi").toFrequency(), (n.endQ - n.startQ) * spq,
        (n.startQ - spanStart) * spq + 0.01, n.velocity);
    }
  }, (spanEnd - spanStart) * spq + tailS, 1, sampleRate);
  return buffer.getChannelData(0);
}
