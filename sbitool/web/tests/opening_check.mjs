/* opening_check.mjs -- the built opening in headless Chrome (specs/SPEC.md block 97, T97i): a test page with the front page's
 * three elements, played whole with the processor as it is and slowed, then the waves at rest; what it observed goes to a
 * JSON file, which sbitool/tests/test_smoke_tool_opening.py asserts on.
 *
 * Run: node opening_check.mjs CONFIG.json
 *   CONFIG: {out, outdir, chrome, userDataDir, puppeteerDir, rates: [1, 4, 6]}
 *   The page and sbitool/web are served here, on 127.0.0.1; every request is recorded and none to another host is let through.
 *   rest: the interval between the page's frames and the cost of one of the waves' at rest; then the time of a fixed
 *   computation on each processor (worker threads: a run that occupies this computer) with the waves moving and covered (P14).
 * Pure ASCII, LF only. */

import { readFileSync, writeFileSync } from 'node:fs';
import { createServer } from 'node:http';
import { createRequire } from 'node:module';
import { availableParallelism } from 'node:os';
import { join } from 'node:path';
import { Worker } from 'node:worker_threads';

const cfg = JSON.parse(readFileSync(process.argv[2], 'utf8')), WEB = new URL('../', import.meta.url);
const sleep = function (ms) { return new Promise(function (r) { setTimeout(r, ms); }); };
const SIZE = { width: 1440, height: 900 }, WORK = 6e8, REPEATS = 5;
const PAGE = '<!doctype html><html><head><meta charset="utf-8"><link rel="icon" href="data:,"><style>body{margin:0;background:#F4F6F1;--ink:#26352B;--accent:#2F6B4F;color:#26352B;font-family:sans-serif}'
  + '#bg{position:fixed;left:0;top:0;width:100vw;height:100vh;z-index:0}#page{position:relative;z-index:1;opacity:0;padding:40px}'
  + '#splash{position:fixed;inset:0;z-index:2;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:18px}#logo{width:min(520px,72vmin);height:min(520px,72vmin)}</style></head>'
  + '<body><canvas id="bg"></canvas><div id="page"><h1>Workflow</h1><button id="b">A step</button></div>'
  + '<div id="splash"><canvas id="logo"></canvas><div id="word" style="font-size:40px">sbitool</div></div><script src="/web/opening.js"></script><script>'
  + 'const $ = (i) => document.getElementById(i), O = window.__o = { u: [], why: null, t0: null, canvases: [] };'
  + 'const P = Waves.palettes.forest; document.body.style.setProperty("--ink", P.ink); document.body.style.setProperty("--accent", P.accent); document.body.style.background = P.ground;'
  + 'window.go = (more) => { O.t0 = performance.now(); O.bg = $("bg"); window.h = Opening.mount(Object.assign({ canvas: $("bg"), logo: $("logo"), word: $("word"), palette: "forest", motion: true, play: true, token: "abcdefgh1",'
  + ' data: () => fetch("/web/shared/logo.json").then((r) => { if (!r.ok) throw new Error(r.status); return r.json(); }),'
  + ' onPage: (u) => { O.u.push(u); $("page").style.opacity = u; }, onDone: (w) => { O.why = w; O.ms = performance.now() - O.t0; $("splash").remove(); } }, more || {})); };'
  + '</script></body></html>';

const obs = { requests: [], errors: [], runs: [], rest: null, busy: null, shots: [] };
const TYPES = { js: 'text/javascript', json: 'application/json' };
const server = createServer(function (q, r) {
  if (q.url === '/') { r.writeHead(200, { 'Content-Type': 'text/html' }); r.end(PAGE); return; }
  const m = /^\/web\/((?:shared\/)?[a-z_]+\.(js|json))$/.exec(q.url);
  try { const b = readFileSync(new URL(m[1], WEB)); r.writeHead(200, { 'Content-Type': TYPES[m[2]] }); r.end(b); } catch (e) { r.writeHead(404); r.end(); }
});
await new Promise(function (r) { server.listen(0, '127.0.0.1', r); });
const base = 'http://127.0.0.1:' + server.address().port;

/** The time [ms] of WORK multiply-adds on every processor at once, the slowest one. */
function occupy() {
  const code = 'const { parentPort, workerData } = require("worker_threads"); const t = process.hrtime.bigint(); let x = 0.5; for (let i = 0; i < workerData; i++) x = x * 1.0000001 + 1e-9; parentPort.postMessage([Number(process.hrtime.bigint() - t) / 1e6, x]);';
  return Promise.all(Array.from({ length: availableParallelism() }, function () { return new Promise(function (res, rej) { const w = new Worker(code, { eval: true, workerData: WORK }); w.on('message', function (m) { res(m[0]); }); w.on('error', rej); }); }))
    .then(function (a) { return Math.max.apply(null, a); });
}

let browser = null;
try {
  const puppeteer = createRequire(join(cfg.puppeteerDir, 'puppeteer-core', 'package.json'))('puppeteer-core');
  browser = await puppeteer.launch({ executablePath: cfg.chrome, headless: true, userDataDir: cfg.userDataDir, args: ['--no-sandbox', '--disable-gpu', '--disable-dev-shm-usage', '--no-first-run',
    '--disable-background-networking', '--disable-component-update', '--host-resolver-rules=MAP * ~NOTFOUND , EXCLUDE 127.0.0.1'] });
  const open = async function () {
    const page = await browser.newPage(); await page.setViewport(Object.assign({ deviceScaleFactor: 1 }, SIZE));
    page.on('request', function (r) { obs.requests.push(r.url()); }); page.on('pageerror', function (e) { obs.errors.push(String(e)); });
    page.on('console', function (m) { if (m.type() === 'error' || m.type() === 'warn') obs.errors.push(m.text()); });
    await page.goto(base + '/', { waitUntil: 'load' }); return page; };
  const read = function () { const o = window.__o; return { why: o.why, ms: o.ms, u: o.u, one: document.querySelectorAll('canvas').length === 1 && document.getElementById('bg') === o.bg && window.h.waves.options().hidden !== undefined,
    clock: window.h.tDone, perf: window.h.perf(), mark: sessionStorage.getItem('sbitool.opening') }; };
  for (const rate of cfg.rates) {
    const page = await open(), cdp = await page.createCDPSession(); await cdp.send('Emulation.setCPUThrottlingRate', { rate: rate });
    await page.evaluate('go()');
    await page.waitForFunction('window.__o.why !== null', { timeout: 60000, polling: 100 });
    const r = await page.evaluate(read); r.rate = rate; obs.runs.push(r);
    const shot = join(cfg.outdir, 'opening_x' + rate + '.png'); await page.screenshot({ path: shot }); obs.shots.push(shot);
    if (rate === 1) {
      await sleep(500);
      obs.rest = await page.evaluate(async function () { window.h.waves.resetPerf(); const t = []; let last = null; const end = performance.now() + 5000;
        await new Promise(function (res) { const f = function (n) { if (last != null) t.push(n - last); last = n; if (n < end) requestAnimationFrame(f); else res(); }; requestAnimationFrame(f); });
        t.sort(function (a, b) { return a - b; }); return { page: { n: t.length, median: t[t.length >> 1], p95: t[Math.floor(t.length * 0.95)] }, waves: window.h.waves.perf() }; });
      const moving = [], still = [], paused = [];      // in turn, so that another load on the machine falls on all three alike
      let frames = 0;
      for (let k = 0; k < REPEATS; k++) { await page.evaluate('h.cover(false); h.waves.resetPerf()'); moving.push(await occupy()); frames += await page.evaluate('h.waves.perf().n'); await page.evaluate('h.cover(true)'); still.push(await occupy()); await page.evaluate('h.cover(false); h.pause()'); paused.push(await occupy()); await page.evaluate('h.resume()'); }
      const seen = await page.evaluate(async function () { const raf = window.requestAnimationFrame; let n = 0; window.requestAnimationFrame = function (f) { n++; return raf.call(window, f); };
        h.pause(); const c = document.getElementById('bg'), a = c.toDataURL(), m = n; await new Promise(function (r) { setTimeout(r, 1000); }); const same = a === c.toDataURL(), asked = n - m; h.resume(); await new Promise(function (r) { setTimeout(r, 500); });
        const moved = a !== c.toDataURL(); window.requestAnimationFrame = raf; return { same: same, asked: asked, moved: moved }; });
      obs.busy = { paused: paused, seen: seen, processors: availableParallelism(), moving: moving, covered: still, frames: frames };
    }
    await page.close();
  }
  // the probe's estimate against the plan's real time (no budget: the plan is always made), at each speed and two window sizes
  obs.probes = [];
  for (const size of [SIZE, { width: 1100, height: 760 }]) for (const rate of cfg.rates) for (let k = 0; k < 2; k++) { const page = await open(); await page.setViewport(Object.assign({ deviceScaleFactor: 1 }, size)); const cdp = await page.createCDPSession(); await cdp.send('Emulation.setCPUThrottlingRate', { rate: rate });
    await page.evaluate('go({ budget: Infinity })'); await page.waitForFunction('window.h.perf().plan_ms !== null', { timeout: 60000, polling: 100 }); const p = await page.evaluate('h.perf()');
    obs.probes.push({ size: size.width + 'x' + size.height, rate: rate, probe: p.probe_ms, estimate: p.estimate_ms, plan: p.plan_ms }); await page.close(); }
  // the data missing: the page is not held back
  { const page = await open(); await page.evaluate('go({ data: () => fetch("/web/shared/nothing.json").then((r) => { if (!r.ok) throw new Error("absent"); return r.json(); }) })');
    await page.waitForFunction('window.__o.why !== null', { timeout: 10000 }); obs.missing = await page.evaluate(read); await page.close(); obs.errors = obs.errors.filter(function (e) { return e.indexOf('404') < 0; }); }
} catch (e) { obs.error = String(e && e.stack || e); }
if (browser) await browser.close();
server.close(); obs.base = base;
writeFileSync(cfg.out, JSON.stringify(obs, null, 1));
process.exit(obs.error ? 1 : 0);
