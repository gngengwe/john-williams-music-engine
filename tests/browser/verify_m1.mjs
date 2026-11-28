// Browser verification of the M1 user-facing loop (handoff §2.2, §13.1).
//
//   cd web && npm run build && npm run verify:browser
//
// Starts `python -m engine serve` on a throwaway data dir, drives headless
// Edge/Chrome through playwright-core, and checks: paragraph + evidence links,
// playback scheduling lifecycle, A/B creation and audio difference (offline
// rendered samples), review flagging, editing, and save/reload.
// It cannot listen: "audio" checks are on scheduled triggers and rendered
// sample buffers, not on what a person hears.
import { spawn } from "node:child_process";
import { mkdtempSync, rmSync, existsSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, resolve, dirname } from "node:path";
import { fileURLToPath } from "node:url";
import { createRequire } from "node:module";

const require = createRequire(join(dirname(fileURLToPath(import.meta.url)), "../../web/package.json"));
const { chromium } = require("playwright-core");

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "../..");
const PORT = 8799;
const URL = `http://127.0.0.1:${PORT}/`;
const SHOT_DIR = process.env.JWME_SHOT_DIR || tmpdir();
const py = process.platform === "win32" ? join(ROOT, ".venv", "Scripts", "python.exe") : join(ROOT, ".venv", "bin", "python");
const dataDir = mkdtempSync(join(tmpdir(), "jwme-verify-"));

const results = [];
const check = (name, ok, detail = "") => {
  results.push({ name, ok, detail });
  console.log(`${ok ? "PASS" : "FAIL"}  ${name}${detail ? `  — ${detail}` : ""}`);
};
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

const server = spawn(py, ["-m", "engine", "serve", "--port", String(PORT), "--data-dir", dataDir], { cwd: ROOT, stdio: "pipe" });
server.stderr.on("data", (d) => process.env.JWME_VERBOSE && process.stderr.write(d));
for (let i = 0; i < 60; i++) {
  try { if ((await fetch(URL + "api/health")).ok) break; } catch { /* not up yet */ }
  await sleep(250);
}

async function launch() {
  for (const channel of ["msedge", "chrome"]) {
    try { return await chromium.launch({ channel, headless: true, args: ["--autoplay-policy=no-user-gesture-required"] }); }
    catch { /* try next */ }
  }
  throw new Error("No Edge/Chrome found for playwright-core");
}

const browser = await launch();
const page = await browser.newPage({ viewport: { width: 1440, height: 1000 } });
const consoleErrors = [];
page.on("console", (m) => m.type() === "error" && consoleErrors.push(m.text()));
page.on("pageerror", (e) => consoleErrors.push(String(e)));
const J = (fn, arg) => page.evaluate(fn, arg);

try {
  await page.goto(URL);
  await page.waitForSelector("[data-testid=paragraph]");

  // ---- 1. title/source line, connected paragraph, authored label --------------
  const source = await page.textContent("[data-testid=source-line]");
  check("source line says synthetic, not John Williams music", /not John Williams music/.test(source));
  const clauses = await page.$$eval("[data-clause-id]", (els) => els.map((e) => e.textContent));
  check("paragraph renders 4 connected clauses", clauses.length === 4, clauses.join(" | "));
  check("reading is labelled as authored demo", (await page.textContent(".reading-meta")).includes("authored demo (handoff)"));
  check("validation: all references resolve", (await page.textContent("[data-testid=validation]")).includes("all references resolve"));

  // ---- 2. clause -> phrase highlight + evidence + replay -----------------------
  await page.click("[data-clause-id=c3]");
  await sleep(400);
  const ev = await page.textContent("[data-testid=evidence]");
  check("clause 3 selects phrase 3 evidence", ev.includes("Phrase 3: Bars 5–6"));
  check("evidence shows computed transposition bar 1→5 (+5)", ev.includes("Bar 5 = bar 1 transposed up 5 semitones"));
  check("evidence shows engine-found bar 2→6 (+7)", ev.includes("Bar 6 = bar 2 transposed up 7 semitones"));
  check("evidence shows register peak E5", ev.includes("Highest melody pitch: E5"));
  check("phrase box selected in timeline", await page.$eval("[data-phrase-id=phrase-3]", (e) => e.classList.contains("sel")));
  const req = await J(() => window.__jwme.request());
  check("clicking the clause replays its phrase span (q16–24)", req && req.spanStart === 16 && req.spanEnd === 24 && (await J(() => window.__jwme.status())) === "playing");
  await page.click("[data-testid=stop]");

  // ---- 3. playback lifecycle ---------------------------------------------------
  await J(() => { window.__jwme.player.log.length = 0; });
  await page.click("[data-clause-id=c1]");          // select phrase 1 + plays it
  await page.click("[data-testid=stop]");
  await J(() => { window.__jwme.player.log.length = 0; });
  await page.click("[data-testid=play]");            // full passage
  await sleep(1600);
  let pos = await J(() => window.__jwme.positionQ());
  let log = await J(() => window.__jwme.log());
  const sched = await J(() => window.__jwme.schedule());
  check("full-passage schedule has 24 melody + 27 accompaniment notes (3+3+3+4+3+4+4+3 voices)",
    sched.filter((n) => n.part === "melody").length === 24 && sched.filter((n) => n.part === "accompaniment").length === 27,
    `${sched.length} notes`);
  const expectedMel = sched.filter((n) => n.part === "melody" && n.startQ <= pos).length;
  const firedMel = log.filter((l) => l.part === "melody").length;
  check("transport advanced ~2.5 q in 1.6 s at 96 BPM", pos > 1.8 && pos < 3.2, `pos=${pos.toFixed(2)} q`);
  check("melody triggers match onsets passed", Math.abs(firedMel - expectedMel) <= 1, `fired ${firedMel}, expected ~${expectedMel}`);
  check("trigger times are on the 60/96 s grid", log.every((l) => Math.abs((l.transportTime / 0.625) - Math.round(l.transportTime / 0.625)) < 1e-6));
  // Pressing play twice quickly must not double schedule.
  await page.click("[data-testid=play]");            // pause
  const pausedAt = await J(() => window.__jwme.positionQ());
  await sleep(500);
  const pausedLater = await J(() => window.__jwme.positionQ());
  check("pause holds position", Math.abs(pausedAt - pausedLater) < 1e-6, `${pausedAt.toFixed(3)} q`);
  await sleep(600);
  check("no hanging voices after pause", (await J(() => window.__jwme.activeVoices())) === 0);
  await J(() => { window.__jwme.player.log.length = 0; });
  await page.click("[data-testid=play]");            // resume
  await page.waitForFunction(() => window.__jwme.log().length > 0, null, { timeout: 3000 }).catch(() => {});
  await sleep(100);
  log = await J(() => window.__jwme.log());
  const resumedFrom = await J(() => window.__jwme.request().fromQ);
  check("resume continues from paused position", Math.abs(resumedFrom - pausedAt) < 1e-6);
  const sustainedRemainder = log.filter((l) => Math.abs(l.transportTime - pausedAt * 0.625) < 1e-6);
  check("resume re-sounds the notes sustained across the pause point", sustainedRemainder.length >= 1,
    `paused at ${pausedAt.toFixed(3)} q; ` + JSON.stringify(log.slice(0, 6)));
  await page.click("[data-testid=play]");
  await page.click("[data-testid=play]");            // rapid pause/resume
  await page.click("[data-testid=play]");
  await page.click("[data-testid=play]");
  await sleep(1400);
  log = await J(() => window.__jwme.log());
  const counts = {};
  for (const l of log) counts[`${l.id}@g${l.gen}p${l.pass}`] = (counts[`${l.id}@g${l.gen}p${l.pass}`] || 0) + 1;
  const dupes = Object.entries(counts).filter(([, n]) => n > 1); // each play() call triggers a note at most once per pass
  check("rapid play/pause clicks do not duplicate scheduled notes", dupes.length === 0, JSON.stringify(dupes));
  await page.click("[data-testid=stop]");
  await sleep(700);
  check("stop releases all voices", (await J(() => window.__jwme.activeVoices())) === 0);
  check("stop clears transport", (await J(() => window.__jwme.status())) === "stopped");

  // Looping a phrase (bars 1–2: 5 s) — check wrap and re-trigger.
  await page.click("[data-phrase-id=phrase-1]");
  await page.check("[data-testid=loop]");
  await J(() => { window.__jwme.player.log.length = 0; });
  await page.click("[data-testid=play]");
  await page.waitForFunction(() => window.__jwme.log().filter((l) => l.id === "m1n1").length >= 2, null, { timeout: 9000 }).catch(() => {});
  await sleep(200);
  log = await J(() => window.__jwme.log());
  pos = await J(() => window.__jwme.positionQ());
  const firstNote = log.filter((l) => l.id === "m1n1");
  check("phrase loop wraps and re-triggers its first note", firstNote.length === 2, `m1n1 fired ${firstNote.length}×; pos=${pos.toFixed(2)}; ${JSON.stringify(firstNote)}`);
  check("loop never schedules notes outside the phrase", log.every((l) => /^(m[12]n|a[12]n)/.test(l.id)));
  await page.click("[data-testid=stop]");
  await page.uncheck("[data-testid=loop]");

  // Melody-only listening
  await page.uncheck("[data-testid=acc-on]");
  check("accompaniment can be muted independently", await J(() => window.__jwme.player.muted.accompaniment === true && window.__jwme.player.muted.melody === false));
  await page.check("[data-testid=acc-on]");

  // ---- 4. A/B creation --------------------------------------------------------------
  await page.click("[data-testid=create-b]");
  await page.waitForSelector("[data-testid=ending-table]");
  const table = await page.textContent("[data-testid=ending-table]");
  check("A/B table: final C5, degree 1 in both", (table.match(/C5/g) || []).length >= 2);
  check("A/B table: root of C vs 4th/11th of G7 outside chord", table.includes("root of C") && table.includes("4th / 11th of G7; outside"));
  check("A/B table: arrival supported vs open ending", table.includes("arrival supported") && table.includes("open ending"));
  const cmpText = await page.textContent("[data-testid=compare]");
  check("melody identical check shown and passing", cmpText.includes("✓ Melody identical"));
  check("only gesture-4 needs review in B", cmpText.includes("Interpretations needing review in B: gesture-4."));
  check("version B is now the listening version", await page.$eval("[data-version=B]", (e) => e.classList.contains("on")));
  check("clause 4 shows review marker in B", await page.$eval("[data-clause-id=c4]", (e) => e.classList.contains("stale")));
  check("clauses 1–3 are not flagged in B", await page.$$eval("[data-clause-id]", (els) => els.slice(0, 3).every((e) => !e.classList.contains("stale"))));
  check("bar-8 chord box marked changed", await page.$eval("[data-chord-id=chord-bar8]", (e) => e.classList.contains("changed")));
  const evB = await page.textContent("[data-testid=evidence]");
  check("evidence (B, phrase 4) says needs review + offers alternative", evB.includes("needs review") && evB.includes("We are nearly there, but I still have something to say."));
  check("rule-based ending proposal in B is open ending", (await page.textContent("[data-testid=ending-proposal]")) === "open ending");

  // Audio difference on actual rendered samples (offline, same synth settings).
  const audio = await J(async () => {
    const d = window.__jwme.getData();
    const A = d.project.versions.find((v) => v.id === "A");
    const B = d.project.versions.find((v) => v.id === "B");
    const sr = 22050;
    const r = window.__jwme.renderOffline;
    const melA = await r(A.events, 96, { melody: true, accompaniment: false }, 0, 32, 0.6, sr);
    const melB = await r(B.events, 96, { melody: true, accompaniment: false }, 0, 32, 0.6, sr);
    const accA = await r(A.events, 96, { melody: false, accompaniment: true }, 0, 32, 0.6, sr);
    const accB = await r(B.events, 96, { melody: false, accompaniment: true }, 0, 32, 0.6, sr);
    let melDiff = 0;
    for (let i = 0; i < melA.length; i++) melDiff = Math.max(melDiff, Math.abs(melA[i] - melB[i]));
    const goertzel = (buf, f, a, b) => {
      const s0 = Math.floor(a * sr), s1 = Math.floor(b * sr), w = 2 * Math.PI * f / sr, c = 2 * Math.cos(w);
      let p1 = 0, p2 = 0;
      for (let i = s0; i < s1; i++) { const p = buf[i] + c * p1 - p2; p2 = p1; p1 = p; }
      return Math.sqrt(p1 * p1 + p2 * p2 - c * p1 * p2) / (s1 - s0);
    };
    const hz = (m) => 440 * Math.pow(2, (m - 69) / 12);
    const bar8 = [17.6, 19.8];       // inside bar 8 (17.5–20 s), after onset transients
    const bar7 = [15.1, 17.4];
    const e = (buf, m, w) => goertzel(buf, hz(m), w[0], w[1]);
    let accPre = 0;
    const n7 = Math.floor(17.4 * sr);
    for (let i = Math.floor(0.05 * sr); i < n7; i++) accPre = Math.max(accPre, Math.abs(accA[i] - accB[i]));
    return {
      samples: melA.length, melDiff, accPre,
      A: { E3: e(accA, 52, bar8), C3: e(accA, 48, bar8), F3: e(accB, 53, bar8) && e(accA, 53, bar8), B2: e(accA, 47, bar8) },
      B: { E3: e(accB, 52, bar8), C3: e(accB, 48, bar8), F3: e(accB, 53, bar8), B2: e(accB, 47, bar8) },
      bar7: { A_F3: e(accA, 53, bar7), B_F3: e(accB, 53, bar7) },
    };
  });
  check("melody-only render identical in A and B (sample-exact)", audio.melDiff === 0, `max |Δ| = ${audio.melDiff}, ${audio.samples} samples`);
  check("accompaniment renders identical before bar 8", audio.accPre < 1e-6, `max |Δ| = ${audio.accPre}`);
  check("bar 8 in A has C3/E3 energy, no F3/B2", audio.A.E3 > 10 * audio.A.F3 && audio.A.C3 > 10 * audio.A.B2,
    JSON.stringify(audio.A));
  check("bar 8 in B has F3/B2 energy, no E3/C3", audio.B.F3 > 10 * audio.B.E3 && audio.B.B2 > 10 * audio.B.C3,
    JSON.stringify(audio.B));

  // A/B switch mid-playback keeps position and leaves no hanging notes.
  await page.click("[data-version=A]");
  await page.click("[data-testid=play]");
  await sleep(1200);
  const before = await J(() => window.__jwme.positionQ());
  await page.click("[data-version=B]");
  await sleep(100);
  const after = await J(() => window.__jwme.request());
  check("A→B switch while playing resumes at the same score position", Math.abs(after.fromQ - before) < 0.4 && after.label === "B",
    `${before.toFixed(2)} → ${after.fromQ.toFixed(2)}`);
  const stillA = await J(() => window.__jwme.schedule().some((n) => n.id === "a8n1"));
  check("after switching, bar-8 schedule uses B's G7 events only", !stillA);
  await page.click("[data-testid=stop]");
  await sleep(700);
  check("no hanging voices after A/B switch + stop", (await J(() => window.__jwme.activeVoices())) === 0);

  // ---- 5. editing in B, review flow, persistence --------------------------------------
  await page.click("[data-phrase-id=phrase-4]");
  await page.click("text=Put this wording in the editor");
  await page.waitForSelector("[data-edit-clause=c4]");
  check("suggested wording placed in editor (not saved yet)", (await page.inputValue("[data-edit-clause=c4]")).startsWith("We are nearly there"));
  await page.fill("[data-edit-clause=c4]", "We are nearly there, but I still have something to say — stay with me.");
  await page.click("text=Save wording");
  await page.waitForSelector("[data-testid=saved-note]");
  await page.click("text=I reviewed it — keep this interpretation");
  const reviewed = await page.waitForFunction(() => document.querySelector("[data-testid=interpretation]")?.getAttribute("data-status") === "current",
    null, { timeout: 5000 }).then(() => true, () => false);
  check("mark-reviewed clears the review flag in B", reviewed && !(await page.$eval("[data-clause-id=c4]", (e) => e.classList.contains("stale"))));

  // Back to A: edit a clause and a phrase boundary; then reload.
  await page.click("[data-version=A]");
  await page.click("text=Edit wording");
  await page.fill("[data-edit-clause=c2]", "You know this one now, but the ending slips away from us.");
  await page.click("text=Save wording");
  await page.waitForFunction(() => document.querySelector("[data-clause-id=c2]")?.textContent?.includes("slips away"));
  await page.selectOption("[data-boundary='1']", "18");
  await page.click("[data-testid=apply-bounds]");
  await page.waitForFunction(() => document.querySelector("[data-phrase-id=phrase-2]")?.textContent?.includes("edited"));
  const staleAfterBounds = await page.$$eval("[data-clause-id]", (els) => els.map((e) => e.classList.contains("stale")));
  check("boundary edit flags dependent clauses (2 & 3), not 1 & 4", JSON.stringify(staleAfterBounds) === JSON.stringify([false, true, true, false]),
    JSON.stringify(staleAfterBounds));

  await page.reload();
  await page.waitForSelector("[data-testid=paragraph]");
  await page.click("[data-version=A]").catch(() => {});
  const c2 = await page.textContent("[data-clause-id=c2]");
  check("A clause edit survives browser reload", c2.includes("slips away from us"));
  check("A boundary edit survives reload", (await page.textContent("[data-phrase-id=phrase-2]")).includes("Bar 3 – Bar 5 beat 3"));
  await page.click("[data-version=B]");
  const c4 = await page.textContent("[data-clause-id=c4]");
  check("B wording survives reload and is marked as your edit", c4.includes("stay with me") &&
    await page.$eval("[data-clause-id=c4]", (e) => e.classList.contains("mine")));
  check("B review status survives reload", !(await page.$eval("[data-clause-id=c4]", (e) => e.classList.contains("stale"))));
  const hist = await (await fetch(URL + "api/projects/synthetic-demo-01")).json();
  check("each save created a revision (B, c4, review, c2, bounds → r5)", hist.project.revision === 5 && hist.history.length === 6, `revision ${hist.project.revision}`);
  check("original authored wording kept in history", hist.project.versions[1].narratives[0].clauses[3].history[0].text === "There—we’ve arrived.");

  await page.click("text=Structural account");
  const structural = await page.textContent("[data-testid=structural]");
  check("structural account (B) reflects the G7 ending", structural.includes("outside the chord") && structural.includes("stays on V7"));

  await page.click("[data-version=A]");
  await page.click("text=One way to hear it");
  await page.click("[data-clause-id=c3]");
  await page.click("[data-testid=stop]");
  await page.screenshot({ path: join(SHOT_DIR, "jwme-m1-A.png"), fullPage: true });
  await page.click("[data-version=B]");
  await page.click("[data-phrase-id=phrase-4]");
  await page.screenshot({ path: join(SHOT_DIR, "jwme-m1-B.png"), fullPage: true });
  check("no console errors", consoleErrors.length === 0, consoleErrors.slice(0, 3).join(" | "));
} catch (e) {
  check("script completed", false, String(e && e.stack || e));
} finally {
  await browser.close();
  server.kill();
  await sleep(300);
  try { rmSync(dataDir, { recursive: true, force: true }); } catch { /* windows lock */ }
}

const failed = results.filter((r) => !r.ok);
console.log(`\n${results.length - failed.length}/${results.length} browser checks passed.` + (existsSync(SHOT_DIR) ? ` Screenshots in ${SHOT_DIR}` : ""));
process.exit(failed.length ? 1 : 0);
