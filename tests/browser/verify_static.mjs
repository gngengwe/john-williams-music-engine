// Browser check of the static (Cloudflare Pages) build.
//   cd web && npm run build:static && npm run verify:static
// Or against the live site:  JWME_URL=https://jwme.ngengwe.com/ npm run verify:static
import { spawn } from "node:child_process";
import { join, resolve, dirname } from "node:path";
import { tmpdir } from "node:os";
import { fileURLToPath } from "node:url";
import { createRequire } from "node:module";

const require = createRequire(join(dirname(fileURLToPath(import.meta.url)), "../../web/package.json"));
const { chromium } = require("playwright-core");
const WEB = resolve(dirname(fileURLToPath(import.meta.url)), "../../web");
const SHOT_DIR = process.env.JWME_SHOT_DIR || tmpdir();
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const results = [];
const check = (name, ok, detail = "") => {
  results.push(ok);
  console.log(`${ok ? "PASS" : "FAIL"}  ${name}${detail ? `  — ${detail}` : ""}`);
};

let server = null;
let URL = process.env.JWME_URL;
if (!URL) {
  URL = "http://127.0.0.1:4179/";
  server = spawn(process.execPath, [join(WEB, "node_modules/vite/bin/vite.js"), "preview", "--outDir", "dist-static",
    "--port", "4179", "--strictPort", "--host", "127.0.0.1"], { cwd: WEB, stdio: "ignore" });
  for (let i = 0; i < 40; i++) { try { if ((await fetch(URL)).ok) break; } catch { /* */ } await sleep(250); }
}

let browser;
for (const channel of ["msedge", "chrome"]) {
  try { browser = await chromium.launch({ channel, headless: true }); break; } catch { /* next */ }
}
const page = await (await browser.newContext({ viewport: { width: 1440, height: 1000 } })).newPage();
const errors = [];
page.on("pageerror", (e) => errors.push(String(e)));
page.on("console", (m) => m.type() === "error" && !/hero\.webp|favicon/.test(m.text()) && errors.push(m.text()));
try {
  await page.goto(URL);
  await page.waitForSelector("[data-testid=paragraph]");
  check("static banner explains precomputed engine output", (await page.textContent("[data-testid=static-note]")).includes("computed ahead of time"));
  check("paragraph renders 4 clauses", (await page.$$("[data-clause-id]")).length === 4);
  await page.click("[data-clause-id=c3]");
  await sleep(300);
  check("evidence from snapshot (bar 5 = bar 1 +5)", (await page.textContent("[data-testid=evidence]")).includes("Bar 5 = bar 1 transposed up 5 semitones"));
  const started = await page.waitForFunction(() => window.__jwme.status() === "playing", null, { timeout: 4000 }).then(() => true, () => false);
  check("playback starts from static build", started);
  await page.click("[data-testid=stop]");
  check("context edits disabled (need local engine)", await page.$eval("fieldset.plain", (f) => f.disabled));
  await page.click("text=Edit wording");
  await page.fill("[data-edit-clause=c1]", "Come with me; let me show you where we can go.");
  await page.click("text=Save wording");
  await page.waitForFunction(() => document.querySelector("[data-clause-id=c1]")?.textContent?.startsWith("Come with me"));
  await page.click("[data-testid=create-b]");
  await page.waitForSelector("[data-testid=ending-table]");
  const t = await page.textContent("[data-testid=ending-table]");
  check("precomputed B comparison shown", t.includes("4th / 11th of G7; outside") && t.includes("open ending"));
  check("clause 4 flagged in B", await page.$eval("[data-clause-id=c4]", (e) => e.classList.contains("stale")));
  check("A wording carried into B", (await page.textContent("[data-clause-id=c1]")).startsWith("Come with me"));
  await page.click("text=I reviewed it — keep this interpretation");
  await page.waitForFunction(() => !document.querySelector("[data-clause-id=c4]")?.classList.contains("stale"));
  await page.reload();
  await page.waitForSelector("[data-testid=paragraph]");
  check("B + edits + review survive reload (localStorage)",
    (await page.$$("[data-version=B]")).length === 1 && (await page.textContent("[data-clause-id=c1]")).startsWith("Come with me")
    && !(await page.$eval("[data-clause-id=c4]", (e) => e.classList.contains("stale"))));
  await page.screenshot({ path: join(SHOT_DIR, "jwme-static.png"), fullPage: false });
  check("no console errors", errors.length === 0, errors.slice(0, 2).join(" | "));
} catch (e) {
  check("script completed", false, String(e?.stack || e));
} finally {
  await browser.close();
  server?.kill();
}
console.log(`\n${results.filter(Boolean).length}/${results.length} static checks passed.`);
process.exit(results.every(Boolean) ? 0 : 1);
