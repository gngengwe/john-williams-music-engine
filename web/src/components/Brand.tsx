// Visual identity "Score & Light": night-hall navy, brass, parchment.
// The hero line is drawn from the passage's actual note table, so the
// decoration is the music itself, not a stock picture.
import type { NoteRowT } from "../types";
import { q } from "../audio/player";

export function LogoMark({ size = 40 }: { size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 48 48" aria-hidden="true" className="logo-mark">
      <rect x="1" y="1" width="46" height="46" rx="11" fill="var(--night-2)" stroke="var(--brass)" strokeWidth="1.5" />
      {[16, 21, 26, 31, 36].map((y) => <line key={y} x1="8" x2="40" y1={y} y2={y} stroke="#5d6f93" strokeWidth="1" />)}
      <path d="M9 34 C 15 30, 18 22, 23 20 S 31 12, 34 14 S 38 22, 40 21" fill="none" stroke="var(--brass)" strokeWidth="2.6" strokeLinecap="round" />
      <circle cx="40" cy="21" r="3.2" fill="var(--brass-hi)" />
    </svg>
  );
}

/** Melody contour across the passage on a five-line staff, from real event data. */
export function HeroContour({ notes, lengthQ, positionQ }: { notes: NoteRowT[]; lengthQ: number; positionQ: number }) {
  const W = 1200, H = 150;
  if (!notes.length) return null;
  const lo = Math.min(...notes.map((n) => n.midi)) - 3;
  const hi = Math.max(...notes.map((n) => n.midi)) + 3;
  const x = (qq: number) => 20 + (qq / lengthQ) * (W - 40);
  const y = (m: number) => 18 + ((hi - m) / (hi - lo)) * (H - 36);
  const pts: [number, number][] = [];
  for (const n of notes) {
    const a = q(n.onset_q), d = q(n.duration_q);
    pts.push([x(a), y(n.midi)], [x(a + d * 0.85), y(n.midi)]);
  }
  let d = `M ${pts[0][0]} ${pts[0][1]}`;
  for (let i = 1; i < pts.length; i++) {
    const [px, py] = pts[i - 1], [cx, cy] = pts[i];
    const mx = (px + cx) / 2;
    d += ` C ${mx} ${py}, ${mx} ${cy}, ${cx} ${cy}`;
  }
  return (
    <svg className="hero-contour" viewBox={`0 0 ${W} ${H}`} preserveAspectRatio="none" aria-hidden="true">
      <defs>
        <linearGradient id="brassline" x1="0" x2="1">
          <stop offset="0" stopColor="var(--brass)" stopOpacity=".35" />
          <stop offset=".72" stopColor="var(--brass-hi)" />
          <stop offset="1" stopColor="var(--brass)" />
        </linearGradient>
        <filter id="glow"><feGaussianBlur stdDeviation="3.5" /></filter>
      </defs>
      {[0, 1, 2, 3, 4].map((i) => <line key={i} x1="0" x2={W} y1={30 + i * 22} y2={30 + i * 22} className="hero-staff" />)}
      <path d={d} fill="none" stroke="var(--brass-hi)" strokeWidth="6" opacity=".25" filter="url(#glow)" />
      <path d={d} fill="none" stroke="url(#brassline)" strokeWidth="2.4" strokeLinecap="round" />
      {notes.map((n) => <circle key={n.event_id} cx={x(q(n.onset_q))} cy={y(n.midi)} r={3} className="hero-dot" />)}
      {positionQ > 0 && <line x1={x(positionQ)} x2={x(positionQ)} y1="6" y2={H - 6} className="hero-playhead" />}
    </svg>
  );
}
