// Browser verification of M2 flows against the real local server:
// passage picker, second passage (Ode to Joy), generic harmony edit on an
// imported mid-bar chord, MusicXML import with explicit part choice, unknown
// key + proposals, starting a reading, and measure-map position labels.
//   cd web && npm run build && npm run verify:m2
import { spawn } from "node:child_process";
import { mkdtempSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, resolve, dirname } from "node:path";
import { fileURLToPath } from "node:url";
import { createRequire } from "node:module";

const require = createRequire(join(dirname(fileURLToPath(import.meta.url)), "../../web/package.json"));
const { chromium } = require("playwright-core");
const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "../..");
const PORT = 8797;
const URL = `http://127.0.0.1:${PORT}/`;
const SHOT_DIR = process.env.JWME_SHOT_DIR || tmpdir();
const py = process.platform === "win32" ? join(ROOT, ".venv", "Scripts", "python.exe") : join(ROOT, ".venv", "bin", "python");
const dataDir = mkdtempSync(join(tmpdir(), "jwme-m2-"));
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const results = [];
const check = (name, ok, detail = "") => {
  results.push(ok);
  console.log(`${ok ? "PASS" : "FAIL"}  ${name}${detail ? `  — ${detail}` : ""}`);
};

const server = spawn(py, ["-m", "engine", "serve", "--port", String(PORT), "--data-dir", dataDir], { cwd: ROOT, stdio: "ignore" });
for (let i = 0; i < 80; i++) { try { if ((await fetch(URL + "api/health")).ok) break; } catch { /* */ } await sleep(250); }

let browser;
for (const channel of ["msedge", "chrome"]) { try { browser = await chromium.launch({ channel, headless: true }); break; } catch { /* */ } }
const page = await browser.newPage({ viewport: { width: 1440, height: 1000 } });
const errors = [];
page.on("pageerror", (e) => errors.push(String(e)));
page.on("console", (m) => m.type() === "error" && !/hero\.webp/.test(m.text()) && errors.push(m.text()));
try {
  await page.goto(URL);
  await page.waitForSelector("[data-testid=paragraph]");
  const options = await page.$$eval("[data-testid=project-picker] option", (o) => o.map((x) => x.value));
  check("picker lists the synthetic demo and Ode to Joy", options.includes("synthetic-demo-01") && options.includes("ode-to-joy-8"), options.join(","));

  // ---- second passage ------------------------------------------------------
  await page.selectOption("[data-testid=project-picker]", "ode-to-joy-8");
  await page.waitForFunction(() => document.querySelector("[data-testid=source-line]")?.textContent?.includes("Ode to Joy"));
  await page.waitForSelector("[data-testid=paragraph]");
  check("URL hash follows the passage", (await page.evaluate(() => location.hash)) === "#ode-to-joy-8");
  const clauses = await page.$$eval("[data-clause-id]", (els) => els.map((e) => e.textContent));
  check("Ode reading: 2 clauses, labelled as written by Claude", clauses.length === 2 &&
    (await page.textContent(".reading-meta")).includes("authored by Claude"));
  await page.click("[data-clause-id=c2]");
  await page.waitForFunction(() => window.__jwme.request()?.spanStart === 16, null, { timeout: 5000 }).catch(() => {});
  const ev = await page.textContent("[data-testid=evidence]");
  check("phrase 2 evidence: bars 5–7 repeat 1–3 and bar 8 = bar 4 −2", ev.includes("Bar 8 = bar 4 transposed down 2 semitones")
    && ev.includes("for the first 12 notes"));
  check("phrase 2 rule proposal is arrival", (await page.textContent("[data-testid=ending-proposal]")) === "arrival supported");
  const req = await page.evaluate(() => window.__jwme.request());
  check("clause replays phrase 2 at the passage tempo (q16–32, 100 BPM)", req.spanStart === 16 && req.spanEnd === 32 && req.qpm === 100);
  await page.click("[data-testid=stop]");
  const pos = await page.textContent("[data-testid=position]");
  check("position label from measure map", pos.startsWith("bar 5, beat 1"), pos);

  // generic harmony edit on the imported mid-bar region (bar 8 second half: D → A7)
  const regions = await page.$$eval("[data-testid=variation-region] option", (o) => o.map((x) => x.value));
  check("variation offers every chord region, last = chord-8b", regions.length === 9 && regions[8] === "chord-8b", regions.join(","));
  check("default replacement is A7 (from the passage)", (await page.inputValue("[data-testid=variation-symbol]")) === "A7");
  await page.click("[data-testid=create-b]");
  await page.waitForSelector("[data-testid=ending-table]");
  const t = await page.textContent("[data-testid=ending-table]");
  check("Ode A/B: arrival vs open, D4 outside A7", t.includes("arrival supported") && t.includes("open ending") && t.includes("of A7; outside"));
  check("Ode B flags gesture-2 only", (await page.textContent("[data-testid=compare]")).includes("needing review in B: gesture-2."));
  check("offered alternative wording shown", (await page.textContent("[data-testid=evidence]")).includes("still the last step hangs in the air"));
  const sched = await page.evaluate(async () => { await window.__jwme.player.play({ events: window.__jwme.getData().project.versions[1].events, qpm: 100, spanStart: 30, spanEnd: 32 }); return window.__jwme.schedule(); });
  await page.click("[data-testid=stop]");
  check("B schedule at q30 sounds the A7 voicing", sched.filter((n) => n.part === "accompaniment").map((n) => n.midi).sort().join(",") === "45,49,52,55",
    sched.map((n) => `${n.id}:${n.midi}`).join(" "));

  // ---- import a MusicXML file with explicit part choice ------------------------
  await page.click("[data-testid=open-import]");
  await page.setInputFiles("[data-testid=import-file]", join(ROOT, "fixtures/musicxml/import-features.musicxml"));
  await page.waitForSelector("[data-part='1']");
  const parts = await page.$$eval(".part-row", (els) => els.map((e) => e.textContent));
  check("import lists both parts, none preselected", parts.length === 2 && !(await page.isEnabled("[data-testid=import-run]")), parts.join(" | "));
  await page.check("[data-part='0']");
  await page.click("[data-testid=import-run]");
  await page.waitForFunction(() => location.hash === "#import-features");
  await page.waitForSelector("[data-testid=structural]");
  check("imported passage opens on the structural account (no reading yet)",
    await page.$eval(".reading [role=tab][aria-selected=true]", (e) => e.textContent === "Structural account"));
  const notes = await page.textContent(".import-notes");
  check("import notes disclose pickup, tie merge, unknown key, default tempo",
    ["Pickup", "tied", "Key mode not declared", "default of 96 BPM"].every((x) => notes.includes(x)));
  check("key proposals listed, not applied", (await page.textContent("[data-testid=key-alternatives]")).includes("G major")
    && (await page.textContent(".context")).includes("Currently: unknown"));
  const roll = await page.$$eval("[data-chord-id] .roman", (els) => els.map((e) => e.textContent));
  check("chord lane says key unknown (no invented Roman numerals)", roll.every((r) => r === "key unknown"), roll.join(","));
  await page.click("text=One way to hear it");
  await page.click("[data-testid=start-reading]");
  await page.waitForSelector("[data-testid=paragraph]");
  const started = await page.$$eval("[data-clause-id]", (els) => els.length);
  const nPhrases = await page.$$eval("[data-phrase-id]", (els) => els.length);
  check("Start a reading creates one clause per phrase", started === nPhrases && started > 0, `${started} clauses, ${nPhrases} phrases`);
  await page.click("[data-testid=key-alternatives] button");
  await page.waitForFunction(() => document.querySelector(".context")?.textContent?.includes("Currently: G major"));
  const roll2 = await page.$$eval("[data-chord-id] .roman", (els) => els.map((e) => e.textContent));
  check("choosing a key proposal computes Roman numerals", roll2.join(",") === "I,V7,I", roll2.join(","));
  check("choosing a key marks the new reading for review", await page.$$eval("[data-clause-id]", (els) => els.some((e) => e.classList.contains("stale"))));
  await page.screenshot({ path: join(SHOT_DIR, "jwme-m2-import.png"), fullPage: true });

  // reload keeps the passage
  await page.reload();
  await page.waitForFunction(() => document.querySelector("[data-testid=source-line]")?.textContent?.includes("Import features"));
  check("reload stays on the imported passage", (await page.evaluate(() => location.hash)) === "#import-features");
  const xml = await (await fetch(URL + "api/projects/import-features/export.musicxml")).text();
  check("MusicXML export available for the imported passage", xml.includes("<score-partwise"));
  // ---- Williams targets, private import, comparison set, profiles -----------
  await page.click("[data-testid=open-catalog]");
  await page.waitForSelector("[data-testid=catalog]");
  const needed = await page.$$eval("[data-target^='jw-'] .badge.warn", (els) => els.length);
  check("catalog lists 10 Williams targets, all 'source needed'", needed === 10, String(needed));
  await page.click("[data-testid=build-all]");
  await page.waitForFunction(() => !document.querySelector("[data-testid=build-all]"), null, { timeout: 120000 });
  await page.waitForFunction(() => document.querySelectorAll("[data-testid=profiles] tbody tr").length >= 7, null, { timeout: 30000 });
  const profRows = await page.$$eval("[data-testid=profiles] tbody tr", (els) => els.map((e) => e.textContent));
  check("profiles table shows demo, Ode and 4 comparison passages", profRows.length >= 7, `${profRows.length} rows`);
  check("comparison passages are marked private (🔒)", profRows.filter((r) => r.includes("🔒")).length >= 4);
  // guided import for a Williams target (a stand-in file; the flow is what is tested)
  await page.click("[data-import-for=jw-close-encounters-signal]");
  await page.waitForSelector("[data-testid=import-panel]");
  await page.setInputFiles("[data-testid=import-file]", join(ROOT, "fixtures/musicxml/import-features.musicxml"));
  await page.waitForSelector("[data-part='0']");
  check("target import warns about copyright and defaults to private",
    (await page.textContent("[data-testid=import-panel]")).includes("copyrighted") &&
    (await page.inputValue("[data-testid=redistribution]")) === "not_allowed");
  await page.check("[data-part='0']");
  await page.fill("[data-testid=m-from]", "1");
  await page.fill("[data-testid=m-to]", "2");
  await page.click("[data-testid=import-run]");
  await page.waitForSelector("[data-testid=private-note]");
  check("imported target passage shows the private-source banner", (await page.textContent("[data-testid=private-note]")).includes("never committed"));
  const pos0 = await page.$$eval("[data-phrase-id]", (els) => els.length);
  check("measure-range import loaded (bars 1–2)", (await page.textContent(".roll")).includes("D7") && pos0 >= 1);
  await page.click("[data-testid=open-catalog]");
  await page.waitForSelector("[data-target=jw-close-encounters-signal] button.link");
  check("catalog shows the target as imported (locked)", (await page.textContent("[data-target=jw-close-encounters-signal]")).includes("🔒"));
  await page.screenshot({ path: join(SHOT_DIR, "jwme-catalog.png"), fullPage: true });

  check("no console errors", errors.length === 0, errors.slice(0, 2).join(" | "));
} catch (e) {
  check("script completed", false, String(e?.stack || e));
} finally {
  await browser.close();
  server.kill();
  await sleep(300);
  try { rmSync(dataDir, { recursive: true, force: true }); } catch { /* */ }
}
console.log(`\n${results.filter(Boolean).length}/${results.length} M2 browser checks passed.`);
process.exit(results.every(Boolean) ? 0 : 1);
